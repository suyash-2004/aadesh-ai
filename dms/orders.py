"""Order service: drafts, lines, pricing, checks, confirmation, placing, undo, approvals.

Every state change goes through transition(). Business refusals return {"ok": False, "reason": ...} so the
agent can speak them; programming errors raise.
"""
import re
from datetime import UTC, date, datetime, timedelta

from . import rules
from .config import RULES
from .models import TRANSITIONS, Approval, Issue, Order, OrderLine, OrderStatus as S
from .repo import Store, new_id

UNITS = {"carton": "carton", "cartons": "carton", "peti": "carton", "case": "carton",
         "box": "box", "boxes": "box", "dabba": "box",
         "piece": "piece", "pieces": "piece", "packet": "piece", "pouch": "piece", "unit": "piece",
         # Tamil (script + spoken). ponytail: latin "petti" left out, ASR writes Hindi "peti" (carton) that way too
         "பெட்டி": "box", "அட்டைப்பெட்டி": "carton", "கேஸ்": "carton", "பாக்கெட்": "piece", "pakket": "piece",
         "paakkettu": "piece"}

YES = ["haan", "han", "haanji", "haan ji", "ha", "yes", "theek hai", "thik hai", "sahi hai", "kar do", "karo",
       "confirm", "done", "ok", "okay", "aama", "aamaa", "sari", "seri", "pakka", "bilkul",
       "aamam", "aamanga", "aamaanga", "podunga", "pottudunga", "ஆமா", "ஆமாம்", "சரி", "போடுங்க"]
NO = ["nahi", "nahin", "na", "no", "ruko", "wait", "mat", "illa", "venda", "cancel mat",
      "illai", "vendam", "vendaam", "irunga", "nillunga", "இல்ல", "இல்லை", "வேண்டாம்", "இருங்க"]


class IllegalTransition(Exception):
    pass


def _has(words: str, phrases: list[str]) -> bool:
    return any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", words) for p in phrases)


def is_clear_yes(words: str) -> bool:
    """Code-level guard: the model alone cannot decide the rep confirmed (PRD transaction safety)."""
    w = words.lower()
    return _has(w, YES) and not _has(w, NO)


def transition(order: Order, to: S) -> None:
    if to not in TRANSITIONS[order.status]:
        raise IllegalTransition(f"{order.status.value} -> {to.value}")
    order.status = to


def delivery_date(today: date | None = None) -> str:
    d = (today or datetime.now(UTC).date()) + timedelta(days=1)
    return (d + timedelta(days=1) if d.weekday() == 6 else d).isoformat()  # no Sunday delivery


def free_stock(s: Store, sku: str) -> int:
    st = s.stock[sku]
    return max(st.available - st.reserved, 0)


def qty_text(s: Store, sku: str, boxes: int, qty: float | None = None, unit: str | None = None) -> str:
    """Show the quantity in the unit the rep used, plus the biggest whole bigger unit in brackets:
    "4 box (1 carton)", "24 piece (2 box)". Lines with no spoken unit (seed history, usual items)
    fall back to cartons-if-whole, else boxes."""
    bpc = s.products[sku].boxes_per_carton
    if unit and qty is not None:
        text = f"{qty:g} {unit}"
        if unit != "carton" and bpc > 1 and boxes % bpc == 0:
            return f"{text} ({boxes // bpc} carton)"
        if unit == "piece":  # whole boxes are guaranteed by set_line
            return f"{text} ({boxes} box)"
        return text
    return f"{boxes // bpc} carton" if bpc > 1 and boxes % bpc == 0 else f"{boxes} box"


def _line_view(s: Store, line: OrderLine) -> dict:
    p = s.products[line.sku]
    return {"sku": line.sku, "name": f"{p.name} {p.pack_size}", "qty": qty_text(s, line.sku, line.boxes, line.qty, line.unit),
            "boxes": line.boxes, "free_boxes": line.free_boxes, "line_total": line.line_total, "offer": line.offer}


# ---------- drafts and lines ----------

def create_order(s: Store, retailer_id: str, rep_id: str, session_id: str) -> Order:
    """One draft per shop visit: resume this rep's open draft for the shop, else open a new one."""
    open_draft = next((o for o in s.orders.values() if o.retailer_id == retailer_id and o.rep_id == rep_id
                       and o.status == S.DRAFT), None)
    if open_draft:
        open_draft.session_id = session_id
        return open_draft
    order = Order(order_id=new_id("O"), retailer_id=retailer_id, rep_id=rep_id, session_id=session_id)
    s.orders[order.order_id] = order
    s.save_order(order)
    s.log("system", "order_created", order_id=order.order_id, session_id=session_id)
    return order


def price(s: Store, order: Order) -> None:
    """Price lines at PTR and apply running schemes. Money in whole rupees."""
    for line in order.lines:
        line.unit_price = s.products[line.sku].ptr
        line.scheme_benefit, line.free_boxes, line.offer = 0, 0, None
    for sc in s.schemes:
        if sc["type"] == "free_goods":
            for line in order.lines:
                if line.sku == sc["sku"] and line.boxes >= sc["min_boxes"]:
                    line.free_boxes = line.boxes // sc["min_boxes"] * sc["free_boxes"]
                    line.offer = sc["name"]
        elif sc["type"] == "percent":
            group = [line for line in order.lines
                     if s.products[line.sku].category == sc.get("category", s.products[line.sku].category)
                     and s.products[line.sku].brand == sc.get("brand", s.products[line.sku].brand)]
            value = sum(line.boxes * line.unit_price for line in group)
            if group and value >= sc.get("min_value", 0) and sum(line.boxes for line in group) >= sc.get("min_boxes", 0):
                for line in group:
                    line.scheme_benefit = round(line.boxes * line.unit_price * sc["pct"] / 100)
                    line.offer = sc["name"]
    for line in order.lines:
        line.line_total = line.boxes * line.unit_price - line.scheme_benefit
    order.subtotal = sum(line.boxes * line.unit_price for line in order.lines)
    after_schemes = sum(line.line_total for line in order.lines)
    order.total = round(after_schemes * (1 - order.extra_discount_pct / 100))
    order.discount = order.subtotal - order.total


def _line_issues(s: Store, order: Order, line: OrderLine) -> list[Issue]:
    p, r = s.products[line.sku], s.retailers[order.retailer_id]
    usual = next((u["avg_boxes"] for u in r.usual_items if u["sku"] == line.sku), None)
    return [i for i in (rules.stock_rule(line.sku, line.boxes, s.stock[line.sku]),
                        rules.anomaly_rule(line.sku, line.boxes, p.boxes_per_carton, usual)) if i]


def substitutes(s: Store, sku: str) -> list[dict]:
    return [{"sku": sub, "name": f"{s.products[sub].name} {s.products[sub].pack_size}", "available": free_stock(s, sub)}
            for sub in s.products[sku].substitute_skus if free_stock(s, sub) > 0]


def set_line(s: Store, order: Order, sku: str, quantity: float, unit: str) -> dict:
    if order.status != S.DRAFT:
        return {"ok": False, "reason": f"ORDER_NOT_EDITABLE ({order.status.value})"}
    if sku not in s.products:
        return {"ok": False, "reason": "UNKNOWN_SKU"}
    p, u = s.products[sku], UNITS.get(unit.lower().strip())
    if not u:
        return {"ok": False, "reason": "UNKNOWN_UNIT", "allowed": ["carton", "box", "piece"]}
    boxes = quantity * {"carton": p.boxes_per_carton, "box": 1, "piece": 1 / p.units_per_box}[u]
    if boxes <= 0 or abs(boxes - round(boxes)) > 1e-6:
        return {"ok": False, "reason": "NOT_WHOLE_BOXES", "boxes": round(boxes, 2),
                "units_per_box": p.units_per_box, "boxes_per_carton": p.boxes_per_carton}
    boxes = round(boxes)
    line = next((x for x in order.lines if x.sku == sku), None)
    if line:
        line.boxes, line.qty, line.unit = boxes, quantity, u
    else:
        line = OrderLine(sku=sku, boxes=boxes, qty=quantity, unit=u, unit_price=p.ptr, line_total=0)
        order.lines.append(line)
    price(s, order)
    issues = _line_issues(s, order, line)
    stock = next((i.code for i in issues if i.code.startswith("STOCK")), None)
    s.save_order(order)
    return {"ok": True, "line": _line_view(s, line),
            "stock": {"STOCK_SHORT": "short", "STOCK_OUT": "out"}.get(stock, "ok"),
            "available": free_stock(s, sku), "substitutes": substitutes(s, sku) if stock else [],
            "issues": [i.model_dump() for i in issues], "order_total": order.total, "order": order}


def remove_line(s: Store, order: Order, sku: str) -> dict:
    if order.status != S.DRAFT:
        return {"ok": False, "reason": f"ORDER_NOT_EDITABLE ({order.status.value})"}
    order.lines = [x for x in order.lines if x.sku != sku]
    price(s, order)
    s.save_order(order)
    return {"ok": True, "lines": len(order.lines), "order_total": order.total, "order": order}


# ---------- checks, confirmation, placing ----------

def _recent_placed(s: Store, order: Order) -> list[Order]:
    since = datetime.now(UTC) - timedelta(hours=RULES.duplicate_window_hours)
    return [o for o in s.orders.values() if o.retailer_id == order.retailer_id and o.order_id != order.order_id
            and o.status == S.PLACED and o.placed_at and o.placed_at >= since]


def evaluate(s: Store, order: Order) -> dict:
    """Read-back summary plus every rule's issues."""
    issues = [i for line in order.lines for i in _line_issues(s, order, line)]
    issues += rules.order_level_issues(order, s.retailers[order.retailer_id], _recent_placed(s, order))
    order.issues = issues
    return {"ok": True, "order_id": order.order_id, "status": order.status.value,
            "shop": s.retailers[order.retailer_id].name, "lines": [_line_view(s, x) for x in order.lines],
            "subtotal": order.subtotal, "discount": order.discount, "total": order.total,
            "delivery_date": order.delivery_date or delivery_date(), "issues": [i.model_dump() for i in issues],
            "cancel_until": order.cancel_until.isoformat() if order.cancel_until else None}


def confirm(s: Store, order: Order, rep_said: str) -> dict:
    if order.status != S.DRAFT:
        return {"ok": False, "reason": f"NOT_A_DRAFT ({order.status.value})"}
    if not order.lines:
        return {"ok": False, "reason": "NO_LINES"}
    if not is_clear_yes(rep_said):
        return {"ok": False, "reason": "NOT_A_CLEAR_YES", "rep_said": rep_said}
    summary = evaluate(s, order)
    stock_left = [i for i in order.issues if i.code in ("STOCK_SHORT", "STOCK_OUT") or i.severity == "BLOCK"]
    if stock_left:
        return {"ok": False, "reason": "FIX_ISSUES_FIRST", "issues": [i.model_dump() for i in stock_left]}
    order.readback_confirmed = True
    transition(order, S.READY)
    s.log("system", "readback_confirmed", order_id=order.order_id, args_summary=rep_said)
    needed = {i.code: i for i in order.issues if i.severity == "APPROVAL"}
    mine = [a for a in s.approvals.values() if a.order_id == order.order_id]
    for code, issue in needed.items():
        if not any(a.type == code and a.status in ("PENDING", "APPROVED") for a in mine):
            create_approval(s, order, code, issue.data, reason=code)  # moves READY -> PENDING_APPROVAL
    pending = [a for a in s.approvals.values() if a.order_id == order.order_id and a.status == "PENDING"]
    if pending and order.status == S.READY:
        transition(order, S.PENDING_APPROVAL)
    s.save_order(order)
    return {"ok": True, "status": order.status.value, "total": summary["total"],
            "approvals": [{"approval_id": a.approval_id, "type": a.type,
                           "manager": s.managers[a.assigned_to]["name"]} for a in pending],
            "issues": summary["issues"]}


def _do_place(s: Store, order: Order) -> None:
    for line in order.lines:
        s.stock[line.sku].available -= line.boxes + line.free_boxes
    s.retailers[order.retailer_id].outstanding += order.total
    now = datetime.now(UTC)
    order.placed_at, order.cancel_until = now, now + timedelta(minutes=RULES.undo_minutes)
    order.delivery_date = delivery_date()
    transition(order, S.PLACED)
    s.save_order(order)
    s.log("system", "order_placed", order_id=order.order_id, session_id=order.session_id,
          result_summary=f"Rs {order.total}, delivery {order.delivery_date}")


def place(s: Store, order: Order) -> dict:
    if order.status == S.PENDING_APPROVAL:
        return {"ok": False, "reason": "WAITING_FOR_APPROVAL"}
    if order.status != S.READY or not order.readback_confirmed:
        return {"ok": False, "reason": f"NOT_CONFIRMED ({order.status.value})"}
    short = [line.sku for line in order.lines if free_stock(s, line.sku) < line.boxes + line.free_boxes]
    if short:
        return {"ok": False, "reason": "STOCK_CHANGED", "skus": short}
    _do_place(s, order)
    return {"ok": True, "order_id": order.order_id, "total": order.total, "delivery_date": order.delivery_date}


def cancel(s: Store, order: Order, rep_said: str) -> dict:
    if order.status != S.PLACED:
        return {"ok": False, "reason": f"NOT_PLACED ({order.status.value})"}
    if datetime.now(UTC) > order.cancel_until:
        return {"ok": False, "reason": "UNDO_WINDOW_OVER", "hint": "only the manager can cancel now"}
    if not is_clear_yes(rep_said):
        return {"ok": False, "reason": "NOT_A_CLEAR_YES"}
    for line in order.lines:
        s.stock[line.sku].available += line.boxes + line.free_boxes
    s.retailers[order.retailer_id].outstanding -= order.total
    transition(order, S.CANCELLED)
    s.save_order(order)
    s.log("system", "order_cancelled", order_id=order.order_id, args_summary=rep_said)
    return {"ok": True, "order_id": order.order_id, "status": order.status.value}


# ---------- approvals ----------

def create_approval(s: Store, order: Order, type_: str, details: dict, reason: str = "") -> Approval:
    for a in s.approvals.values():
        if a.order_id == order.order_id and a.type == type_ and a.status == "PENDING":
            return a
    a = Approval(approval_id=new_id("A"), order_id=order.order_id, type=type_, details={**details, "reason": reason},
                 requested_by=order.rep_id, assigned_to=s.reps[order.rep_id]["manager_id"])
    s.approvals[a.approval_id] = a
    order.approval_ids.append(a.approval_id)
    if order.status == S.READY:
        transition(order, S.PENDING_APPROVAL)
    s.save_approval(a)
    s.save_order(order)
    s.log("approval", "approval_requested", order_id=order.order_id, args_summary=f"{type_}: {reason}")
    return a


def decide(s: Store, approval_id: str, decision: str, note: str, by: str) -> dict:
    a = s.approvals[approval_id]
    order = s.orders[a.order_id]
    if a.status != "PENDING":
        return {"ok": False, "reason": f"ALREADY_{a.status}"}
    a.status = "APPROVED" if decision.upper().startswith("APPROVE") else "REJECTED"
    a.note, a.decided_by, a.decided_at = note, by, datetime.now(UTC)
    s.save_approval(a)
    s.log("approval", f"approval_{a.status.lower()}", order_id=order.order_id, args_summary=note)
    if order.status == S.PENDING_APPROVAL:
        others = [x for x in s.approvals.values() if x.order_id == order.order_id and x.approval_id != a.approval_id]
        if a.status == "REJECTED":
            order.readback_confirmed = False
            transition(order, S.DRAFT)  # rep edits: smaller order, cash on delivery...
            s.save_order(order)
        elif all(x.status == "APPROVED" for x in others):
            _do_place(s, order)  # placed by the DMS itself, so it never depends on the voice session
    return {"ok": True, **approval_view(s, a)}


def approval_view(s: Store, a: Approval) -> dict:
    order, r = s.orders[a.order_id], s.retailers[s.orders[a.order_id].retailer_id]
    return {**a.model_dump(mode="json"), "order_status": order.status.value, "delivery_date": order.delivery_date,
            "decided_by_name": s.managers.get(a.decided_by or "", {}).get("name", a.decided_by),
            "shop": r.name, "rep": s.reps[order.rep_id]["name"], "order_total": order.total,
            "lines": [{"name": v["name"], "qty": v["qty"]} for v in (_line_view(s, x) for x in order.lines)],
            "outstanding": r.outstanding, "credit_limit": r.credit_limit, "oldest_overdue_days": r.oldest_overdue_days}


# ---------- end-of-day report (PRD FR-34; Gemini only rewords these facts, voice/summary.py) ----------

IST = timedelta(hours=5, minutes=30)


def day_report(s: Store, rep_ids: list[str], day: date | None = None, said_limit: int = 60) -> dict:
    """Today's facts for the given reps, all computed here: orders, totals, approvals and what the rep said."""
    ist = lambda d: (d + IST).date()  # ponytail: reps' day is India time; one zone for all users
    day = day or ist(datetime.now(UTC))
    orders = [o for o in s.orders.values() if o.rep_id in rep_ids and o.session_id != "seed" and o.lines
              and ist(o.created_at) == day and o.status in (S.PLACED, S.CANCELLED, S.PENDING_APPROVAL)]
    approvals = [s.approvals[a] for o in orders for a in o.approval_ids if a in s.approvals]
    placed = [o for o in orders if o.status == S.PLACED]
    said = [e for e in s.events if e["name"] == "rep_said" and e.get("rep_id") in rep_ids
            and ist(datetime.fromisoformat(e["ts"])) == day and e.get("args_summary")][-said_limit:]
    return {
        "date": day.isoformat(),
        "reps": [{"rep_id": r, "name": s.reps[r]["name"], "language": s.reps[r]["languages"][0]} for r in rep_ids],
        "totals": {"orders_placed": len(placed), "value_placed": sum(o.total for o in placed),
                   "cancelled": sum(o.status == S.CANCELLED for o in orders),
                   "awaiting_approval": sum(o.status == S.PENDING_APPROVAL for o in orders),
                   "approved": sum(a.status == "APPROVED" for a in approvals),
                   "rejected": sum(a.status == "REJECTED" for a in approvals),
                   "exceptions_caught": sum(len(o.issues) for o in orders)},
        "orders": [{"order_id": o.order_id, "rep": s.reps[o.rep_id]["name"], "shop": s.retailers[o.retailer_id].name,
                    "owner": s.retailers[o.retailer_id].owner_name, "status": o.status.value, "total": o.total,
                    "delivery_date": o.delivery_date and date.fromisoformat(o.delivery_date).strftime("%a %d %b"),
                    "lines": [{"name": v["name"], "qty": v["qty"], "free_boxes": v["free_boxes"]}
                              for v in (_line_view(s, x) for x in o.lines)],
                    "offers": sorted({x.offer for x in o.lines if x.offer}),
                    "issues": sorted({i.code for i in o.issues}),
                    "approvals": [{"type": a.type, "status": a.status, "note": a.note}
                                  for a in approvals if a.order_id == o.order_id]} for o in orders],
        "rep_said": [{"i": i, "rep": s.reps[e["rep_id"]]["name"], "text": e["args_summary"]} for i, e in enumerate(said)],
    }

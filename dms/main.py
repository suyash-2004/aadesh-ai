"""Mock DMS API. Endpoints: docs/PRD.md → Mock DMS REST API.

uv run uvicorn dms.main:app --port 8081     (DMS_FIRESTORE=1 mirrors writes to Firestore)
"""
from dotenv import load_dotenv

load_dotenv()

from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import orders as svc
from . import search
from .models import Approval, Order, OrderStatus
from .repo import Store

app = FastAPI(title="Aadesh AI — mock DMS")
store = Store.load()


@app.exception_handler(svc.IllegalTransition)
async def illegal(_: Request, e: svc.IllegalTransition):
    return JSONResponse(status_code=409, content={"ok": False, "reason": f"ILLEGAL_TRANSITION {e}"})


def get(d: dict, key: str, what: str):
    if key not in d:
        raise HTTPException(404, f"{what} {key} not found")
    return d[key]


def product_view(p) -> dict:
    free = svc.free_stock(store, p.sku)
    # short vs the asked quantity is set_line's call; a fixed threshold here made the agent call 4 of 4 boxes "short"
    stock = "out" if free == 0 else "ok"
    view = {"sku": p.sku, "name": f"{p.name} {p.pack_size}", "price_per_box": p.ptr,
            "units_per_box": p.units_per_box, "boxes_per_carton": p.boxes_per_carton, "stock": stock, "available": free}
    if stock != "ok":  # so the agent offers the catalogue substitute, not a guess
        view["substitutes"] = svc.substitutes(store, p.sku)
    return view


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "service": "dms"}


# ---------- catalogue and shops ----------

@app.get("/retailers/search")
async def retailers_search(q: str) -> dict:
    res = search.rank(q, store.retailer_index, limit=3)
    return {"ambiguous": res["ambiguous"], "matches": [
        {"retailer_id": r["retailer_id"], "name": r["name"], "area": r["area"], "owner": r["owner_name"],
         "status": r["status"], "score": sc} for sc, r in res["matches"]]}


@app.get("/beats/{rep_id}")
async def beat(rep_id: str) -> dict:
    """Today's route for the rep app: shops on the rep's beats with credit flags."""
    rep = get(store.reps, rep_id, "rep")
    shops = [r for r in store.retailers.values() if r.beat_id in rep["beat_ids"]]
    return {"rep": rep["name"], "shops": [
        {"retailer_id": r.retailer_id, "name": r.name, "area": r.area, "outstanding": r.outstanding,
         "credit_limit": r.credit_limit, "over_limit": r.outstanding > 0.8 * r.credit_limit,
         "overdue": r.oldest_overdue_days > svc.RULES.overdue_days} for r in shops]}


@app.get("/retailers/{retailer_id}")
async def retailer(retailer_id: str) -> dict:
    r = get(store.retailers, retailer_id, "retailer")
    usual = [{**u, "name": f"{store.products[u['sku']].name} {store.products[u['sku']].pack_size}"}
             for u in r.usual_items]
    return {**r.model_dump(exclude={"aliases"}), "usual_items": usual}


@app.get("/products/search")
async def products_search(q: str, pack: str = "") -> dict:
    res = search.rank(f"{q} {pack}".strip(), store.product_index)
    return {"ambiguous": res["ambiguous"],
            "matches": [{**product_view(store.products[p["sku"]]), "score": sc} for sc, p in res["matches"]]}


@app.get("/inventory/{sku}")
async def inventory(sku: str) -> dict:
    return product_view(get(store.products, sku, "sku"))


# ---------- orders ----------

class NewOrder(BaseModel):
    retailer_id: str
    rep_id: str
    session_id: str = ""


class LineIn(BaseModel):
    sku: str
    quantity: float
    unit: str


class Said(BaseModel):
    rep_said: str


@app.post("/orders")
async def create_order(body: NewOrder) -> dict:
    r = get(store.retailers, body.retailer_id, "retailer")
    get(store.reps, body.rep_id, "rep")
    o = svc.create_order(store, body.retailer_id, body.rep_id, body.session_id)
    flags = [f for f, on in [("OVERDUE", r.oldest_overdue_days > svc.RULES.overdue_days),
                             ("NEAR_CREDIT_LIMIT", r.outstanding > 0.8 * r.credit_limit),
                             ("BLOCKED", r.status == "blocked")] if on]
    usual = [{"sku": u["sku"], "name": f"{store.products[u['sku']].name} {store.products[u['sku']].pack_size}",
              "qty": svc.qty_text(store, u["sku"], round(u["avg_boxes"]))} for u in r.usual_items[:3]]
    return {"order_id": o.order_id, "shop": r.name, "status": o.status.value, "lines": len(o.lines),
            "outstanding": r.outstanding, "credit_limit": r.credit_limit, "flags": flags, "usual_items": usual}


@app.get("/orders")
async def list_orders(session_id: str = "", retailer_id: str = "", status: str = "") -> list[Order]:
    return [o for o in store.orders.values() if (not session_id or o.session_id == session_id)
            and (not retailer_id or o.retailer_id == retailer_id) and (not status or o.status.value == status)]


@app.get("/orders/{order_id}")
async def read_order(order_id: str) -> Order:
    return get(store.orders, order_id, "order")


@app.put("/orders/{order_id}/lines")
async def set_line(order_id: str, body: LineIn) -> dict:
    return svc.set_line(store, get(store.orders, order_id, "order"), body.sku, body.quantity, body.unit)


@app.delete("/orders/{order_id}/lines/{sku}")
async def remove_line(order_id: str, sku: str) -> dict:
    return svc.remove_line(store, get(store.orders, order_id, "order"), sku)


@app.post("/orders/{order_id}/evaluate")
async def evaluate(order_id: str) -> dict:
    return svc.evaluate(store, get(store.orders, order_id, "order"))


@app.post("/orders/{order_id}/confirm")
async def confirm(order_id: str, body: Said) -> dict:
    return svc.confirm(store, get(store.orders, order_id, "order"), body.rep_said)


@app.post("/orders/{order_id}/place")
async def place(order_id: str) -> dict:
    return svc.place(store, get(store.orders, order_id, "order"))


@app.post("/orders/{order_id}/cancel")
async def cancel(order_id: str, body: Said) -> dict:
    return svc.cancel(store, get(store.orders, order_id, "order"), body.rep_said)


# ---------- approvals ----------

class ApprovalIn(BaseModel):
    order_id: str
    type: str
    reason: str = ""
    discount_pct: float | None = None


class Decision(BaseModel):
    decision: str  # APPROVE or REJECT
    note: str = ""
    by: str = "mgr1"


@app.post("/approvals")
async def create_approval(body: ApprovalIn) -> dict:
    o = get(store.orders, body.order_id, "order")
    if body.type not in Approval.model_fields["type"].annotation.__args__:
        raise HTTPException(422, "type must be CREDIT_LIMIT, OVERDUE or DISCOUNT")
    if body.type == "DISCOUNT" and body.discount_pct is not None:
        o.extra_discount_pct = body.discount_pct
        svc.price(store, o)
        if body.discount_pct <= svc.RULES.max_extra_discount_pct:
            store.save_order(o)
            return {"ok": True, "approval_needed": False, "order_total": o.total}
    a = svc.create_approval(store, o, body.type, {"discount_pct": body.discount_pct}, body.reason)
    return {"ok": True, "approval_needed": True, "approval_id": a.approval_id,
            "manager": store.managers[a.assigned_to]["name"], "order_status": o.status.value}


@app.get("/approvals")
async def list_approvals(status: str = "", order_id: str = "", manager_id: str = "", rep_id: str = "") -> list[dict]:
    items = sorted(store.approvals.values(), key=lambda a: a.created_at)
    return [svc.approval_view(store, a) for a in items if (not status or a.status == status)
            and (not order_id or a.order_id == order_id) and (not manager_id or a.assigned_to == manager_id)
            and (not rep_id or a.requested_by == rep_id)]


@app.post("/approvals/{approval_id}/decide")
async def decide(approval_id: str, body: Decision) -> dict:
    get(store.approvals, approval_id, "approval")
    return svc.decide(store, approval_id, body.decision, body.note, body.by)


# ---------- visibility ----------

@app.get("/metrics/summary")
async def metrics() -> dict:
    today = datetime.now(UTC).date()
    placed = [o for o in store.orders.values() if o.status == OrderStatus.PLACED and o.placed_at
              and o.placed_at.date() == today and o.session_id != "seed"]
    automated = [o for o in placed if not o.approval_ids]
    lat = sorted(e["latency_ms"] for e in store.events if e["kind"] == "turn" and e.get("latency_ms"))
    pct = lambda p: lat[min(int(len(lat) * p), len(lat) - 1)] if lat else None  # noqa: E731
    return {"orders_placed_today": len(placed), "value_today": sum(o.total for o in placed),
            "automation_rate": round(len(automated) / len(placed), 2) if placed else None,
            "pending_approvals": sum(a.status == "PENDING" for a in store.approvals.values()),
            "exceptions_caught": sum(len(o.issues) for o in store.orders.values() if o.session_id != "seed"),
            "latency_p50_ms": pct(0.5), "latency_p90_ms": pct(0.9), "turns_measured": len(lat),
            "languages": sorted({e["args_summary"] for e in store.events if e["name"] == "language"}),
            "cost_per_order_inr": None}  # Phase 8: from token usage


class EventIn(BaseModel):
    kind: str
    name: str
    session_id: str | None = None
    order_id: str | None = None
    rep_id: str | None = None
    args_summary: str | None = None
    result_summary: str | None = None
    latency_ms: int | None = None


@app.post("/events")
async def add_event(body: EventIn) -> dict:
    return store.log(**body.model_dump())


@app.get("/events")
async def list_events(session_id: str = "", limit: int = 100) -> list[dict]:
    return [e for e in store.events if not session_id or e.get("session_id") == session_id][-limit:]


@app.get("/reports/day")
async def report_day(rep_id: str = "", manager_id: str = "") -> dict:
    """End-of-day facts for one rep, or every rep under a manager (voice/summary.py turns them into text)."""
    reps = [rep_id] if rep_id else [r for r, v in store.reps.items() if manager_id and v["manager_id"] == manager_id]
    if not reps or any(r not in store.reps for r in reps):
        raise HTTPException(404, "pass a known rep_id or manager_id")
    return svc.day_report(store, reps)


@app.get("/sessions")
async def sessions(limit: int = 20) -> list[dict]:
    """Latest voice sessions seen in the event log, newest first (ops dashboard picker)."""
    last: dict[str, dict] = {}
    for e in store.events:
        if sid := e.get("session_id"):
            last[sid] = {"session_id": sid, "last_ts": e["ts"], "order_id": e.get("order_id") or
                         last.get(sid, {}).get("order_id")}
    return sorted(last.values(), key=lambda s: s["last_ts"], reverse=True)[:limit]

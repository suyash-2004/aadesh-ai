"""The 11 agent tools. Each is a thin async wrapper over the mock DMS REST API.

ADK builds tool declarations from type hints + docstrings, so keep docstrings clear. Shared state
(order_id, retailer_id) lives in tool_context.state. Return only what the agent must speak: results are
re-billed every turn. Every call is timed, logged to the DMS events log (mirrored to Firestore) and pushed
to the rep app as an action-log line; order changes also push the draft card.
"""
import asyncio
import os
import time
from collections.abc import Awaitable, Callable

import httpx
from google.adk.tools import FunctionTool, ToolContext
from google.genai import types

DMS = httpx.AsyncClient(base_url=os.getenv("DMS_URL", "http://localhost:8081"), timeout=3.0)

# session_id -> coroutine that sends a JSON message to that rep app (registered by voice/main.py)
clients: dict[str, Callable[[dict], Awaitable[None]]] = {}
# session_id -> number of rep turns so far (voice/main.py bumps it on every final rep utterance or typed text)
rep_turns: dict[str, int] = {}
# session_id -> LiveRequestQueue, so the approval watcher can speak into the live session
queues: dict = {}
_bg: set[asyncio.Task] = set()


async def _call(method: str, path: str, **kw) -> tuple[dict | list, int]:
    t0 = time.perf_counter()
    try:  # a failed tool must not kill the live session; the agent speaks the error instead
        r = await DMS.request(method, path, **kw)
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        data = {"ok": False, "error": f"DMS unavailable ({type(e).__name__})"}
    return data, int((time.perf_counter() - t0) * 1000)


async def _push_to(session_id: str, msg: dict) -> None:
    if send := clients.get(session_id):
        try:
            await send(msg)
        except Exception:  # rep app gone; the order is safe in the DMS
            clients.pop(session_id, None)


async def _push(ctx: ToolContext, msg: dict) -> None:
    await _push_to(ctx.session.id, msg)


def _spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _bg.add(task)
    task.add_done_callback(_bg.discard)


async def approval_watcher(session_id: str, order_id: str) -> None:
    """Poll the DMS for the manager's decision and tell the live session, so the agent speaks up unprompted.
    The DMS places approved orders itself, so nothing is lost if the rep has already left."""
    data, _ = await _call("GET", "/approvals", params={"order_id": order_id})
    seen = {a["approval_id"] for a in data if a["status"] != "PENDING"} if isinstance(data, list) else set()
    while session_id in queues:  # ponytail: 1.5 s poll; a Firestore listener if this ever needs to scale
        await asyncio.sleep(1.5)
        data, _ = await _call("GET", "/approvals", params={"order_id": order_id})
        if not isinstance(data, list):
            continue
        for a in data:
            if a["status"] == "PENDING" or a["approval_id"] in seen:
                continue
            seen.add(a["approval_id"])
            text = (f"[system event] Approval {a['approval_id']} ({a['type']}) {a['status']} by "
                    f"{a.get('decided_by_name') or a.get('decided_by')}. Note: {a.get('note') or 'none'}. "
                    f"Order {order_id} status: {a['order_status']}"
                    + (f", delivery {a['delivery_date']}." if a["order_status"] == "PLACED" else ".")
                    + (" Tell the rep the note, then offer: a smaller order within the limit, or cash on delivery."
                       if a["status"] == "REJECTED" else ""))
            if q := queues.get(session_id):
                q.send_content(types.Content(role="user", parts=[types.Part(text=text)]))
            await _push_to(session_id, {"type": "approval", "id": a["approval_id"], "status": a["status"],
                                        "note": a.get("note", "")})
            card, _ = await _call("POST", f"/orders/{order_id}/evaluate")
            await _push_to(session_id, {"type": "order", "order": card})
            await DMS.post("/events", json={"kind": "approval", "name": f"announced_{a['status'].lower()}",
                                            "session_id": session_id, "order_id": order_id})
        if data and all(a["status"] != "PENDING" for a in data):
            return


def _summary(data) -> str:
    if isinstance(data, list):
        return f"{len(data)} items"
    if data.get("ok") is False:
        return str(data.get("reason") or data.get("error"))
    if "matches" in data:
        top = data["matches"][0]["name"] if data["matches"] else "none"
        return f"{len(data['matches'])} matches, top {top}" + (" (ambiguous)" if data.get("ambiguous") else "")
    if "line" in data:
        return f"{data['line']['qty']} {data['line']['name']}, stock {data['stock']}"
    if "status" in data:
        return f"{data['status']}" + (f", Rs {data['total']}" if "total" in data else "")
    return ", ".join(list(data)[:4])


ASK_REASONS = ("NOT_WHOLE_BOXES", "UNKNOWN_UNIT")


async def _run(ctx: ToolContext, name: str, args: dict, method: str, path: str, **kw):
    data, ms = await _call(method, path, **kw)
    ok = not (isinstance(data, dict) and data.get("ok") is False)
    summary = _summary(data)
    status = "ok" if ok else "error"
    if not ok and str(data.get("reason", "")).startswith(ASK_REASONS):  # a question for the rep, not a failure
        status = "ask"
        if data["reason"] == "NOT_WHOLE_BOXES":
            summary = f"{args.get('qty')} {args.get('unit')} = {data['boxes']} box, asking rep carton/box/piece"
    await _push(ctx, {"type": "tool", "name": name, "status": status, "ms": ms, "summary": summary})
    event = {"kind": "tool_call", "name": name, "session_id": ctx.session.id, "order_id": ctx.state.get("order_id"),
             "args_summary": str(args)[:200], "result_summary": summary, "latency_ms": ms}
    _spawn(DMS.post("/events", json=event))  # fire-and-forget; don't slow the turn
    return data


async def _push_order(ctx: ToolContext) -> None:
    if order_id := ctx.state.get("order_id"):
        card, _ = await _call("POST", f"/orders/{order_id}/evaluate")
        await _push(ctx, {"type": "order", "order": card})


def _no_order() -> dict:
    return {"ok": False, "reason": "NO_ORDER_STARTED: find the shop and call start_order first"}


# ---------- tools ----------

async def find_retailer(query: str, tool_context: ToolContext) -> dict:
    """Find a shop from spoken words: shop name, owner name or area. Returns up to 3 matches.
    If ambiguous=true, ask which one, naming the area."""
    data = await _run(tool_context, "find_retailer", {"q": query}, "GET", "/retailers/search", params={"q": query})
    if isinstance(data, dict) and data.get("matches") and not data.get("ambiguous"):
        data["matches"] = data["matches"][:1]  # clear winner: don't show runners-up, the model asks about them
    return data


async def start_order(retailer_id: str, tool_context: ToolContext) -> dict:
    """Open (or resume) the draft order for a shop. Returns order_id, balance, credit limit, flags
    (OVERDUE, NEAR_CREDIT_LIMIT) and the shop's usual items."""
    data = await _run(tool_context, "start_order", {"retailer_id": retailer_id}, "POST", "/orders",
                      json={"retailer_id": retailer_id, "rep_id": tool_context.state.get("rep_id", "rep1"),
                            "session_id": tool_context.session.id})
    if "order_id" in data:
        tool_context.state["order_id"] = data["order_id"]
        tool_context.state["retailer_id"] = retailer_id
        await _push_order(tool_context)
    return data


async def search_products(query: str, pack_hint: str = "", tool_context: ToolContext = None) -> dict:
    """Find catalogue items for a spoken product name. pack_hint is the spoken pack size if any, e.g. "70 gram".
    If ambiguous=true, ask ONE short question naming the top options (e.g. "Maggi 70 gram ya 280 gram?")."""
    data = await _run(tool_context, "search_products", {"q": query, "pack": pack_hint}, "GET", "/products/search",
                      params={"q": query, "pack": pack_hint})
    if data.get("ambiguous"):  # remember the options; set_line refuses them until the rep answers
        tool_context.state["pending_choice"] = {"skus": [m["sku"] for m in data["matches"]],
                                                "turn": rep_turns.get(tool_context.session.id, 0)}
    return data


async def set_line(sku: str, quantity: float, unit: str, tool_context: ToolContext) -> dict:
    """Add a product line to the current order, or change its quantity (corrections replace the line).
    unit is one of: carton, box, piece. quantity in digits. Use the sku returned by search_products.
    Returns the line, stock status (ok, short, out), available boxes, substitutes and issues."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    pending = tool_context.state.get("pending_choice")
    if pending and sku in pending["skus"] and pending["turn"] == rep_turns.get(tool_context.session.id, 0):
        # code-level guard: the model picked a pack the rep never chose (seen in a real test: it added all 3)
        return {"ok": False, "reason": "ASK_REP_FIRST: search was ambiguous; ask which one, then call set_line"}
    data = await _run(tool_context, "set_line", {"sku": sku, "qty": quantity, "unit": unit}, "PUT",
                      f"/orders/{order_id}/lines", json={"sku": sku, "quantity": quantity, "unit": unit})
    data.pop("order", None)
    await _push_order(tool_context)
    return data


async def remove_line(sku: str, tool_context: ToolContext) -> dict:
    """Remove a product line from the current order."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    data = await _run(tool_context, "remove_line", {"sku": sku}, "DELETE", f"/orders/{order_id}/lines/{sku}")
    data.pop("order", None)
    await _push_order(tool_context)
    return data


async def get_order_summary(tool_context: ToolContext) -> dict:
    """Get the read-back summary (shop, lines with qty, totals, offers, delivery date) and every rule issue.
    Call this when the rep says the order is complete, then read it back briefly."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    return await _run(tool_context, "get_order_summary", {}, "POST", f"/orders/{order_id}/evaluate")


async def confirm_readback(rep_said: str, tool_context: ToolContext) -> dict:
    """Record the rep's confirmation after the read-back. rep_said = the rep's exact words.
    Returns status READY (then call place_order) or PENDING_APPROVAL (manager asked), or a refusal reason."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    data = await _run(tool_context, "confirm_readback", {"rep_said": rep_said}, "POST",
                      f"/orders/{order_id}/confirm", json={"rep_said": rep_said})
    await _push_order(tool_context)
    if data.get("status") == "PENDING_APPROVAL":
        await _push(tool_context, {"type": "approval", "id": data["approvals"][0]["approval_id"], "status": "PENDING",
                                   "manager": data["approvals"][0]["manager"]})
        _spawn(approval_watcher(tool_context.session.id, order_id))
    return data


async def request_approval(type: str, reason: str, discount_pct: float = 0, tool_context: ToolContext = None) -> dict:
    """Ask the area manager to approve. type: CREDIT_LIMIT, OVERDUE or DISCOUNT (with discount_pct).
    Credit and overdue approvals are raised automatically by confirm_readback; use this mainly for discounts."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    body = {"order_id": order_id, "type": type, "reason": reason, "discount_pct": discount_pct or None}
    data = await _run(tool_context, "request_approval", body, "POST", "/approvals", json=body)
    if data.get("approval_needed"):
        _spawn(approval_watcher(tool_context.session.id, order_id))
    return data


async def place_order(tool_context: ToolContext) -> dict:
    """Place the current order. Only works after confirm_readback returned READY. Never tell the rep the order
    is placed unless this returns ok=true with an order_id. Then say the order id and delivery date."""
    if not (order_id := tool_context.state.get("order_id")):
        return _no_order()
    data = await _run(tool_context, "place_order", {}, "POST", f"/orders/{order_id}/place")
    if data.get("ok"):
        tool_context.state["last_placed_order_id"] = order_id
    await _push_order(tool_context)
    return data


async def cancel_order(rep_said: str, order_id: str = "", tool_context: ToolContext = None) -> dict:
    """Undo a placed order within 2 minutes, only after the rep clearly asks. rep_said = the rep's exact words.
    order_id defaults to the order just placed."""
    order_id = order_id or tool_context.state.get("last_placed_order_id", "")
    if not order_id:
        return {"ok": False, "reason": "NO_PLACED_ORDER"}
    data = await _run(tool_context, "cancel_order", {"order_id": order_id, "rep_said": rep_said}, "POST",
                      f"/orders/{order_id}/cancel", json={"rep_said": rep_said})
    await _push_order(tool_context)
    return data


async def suggest_usual_items(retailer_id: str, tool_context: ToolContext) -> dict:
    """Suggest up to 3 items this shop usually buys, with usual quantity."""
    data = await _run(tool_context, "suggest_usual_items", {"retailer_id": retailer_id}, "GET",
                      f"/retailers/{retailer_id}")
    return {"usual_items": data.get("usual_items", [])[:3]} if "usual_items" in data else data


def blocking(fn) -> FunctionTool:
    """Gemini 3.8 Live runs tools non-blocking by default; order tools must finish before the agent speaks."""
    tool = FunctionTool(fn)
    tool.behavior = types.Behavior.BLOCKING
    return tool


ALL = [blocking(f) for f in (find_retailer, start_order, search_products, set_line, remove_line, get_order_summary,
                             confirm_readback, request_approval, place_order, cancel_order, suggest_usual_items)]

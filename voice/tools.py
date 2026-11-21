"""The 11 agent tools. Each is a thin async wrapper over the mock DMS REST API.

ADK builds tool declarations from type hints + docstrings, so keep docstrings clear.
Shared state (order_id, retailer_id) lives in tool_context.state. Return only what the agent
must speak. Spec: docs/PRD.md → Agent tools; implementation notes: docs/BUILD_PLAN.md → Phase 4/5.
"""
import os
import time

import httpx
from google.adk.tools import ToolContext

DMS = httpx.AsyncClient(base_url=os.getenv("DMS_URL", "http://localhost:8081"), timeout=3.0)


async def _call(method: str, path: str, **kw) -> tuple[dict, int]:
    t0 = time.perf_counter()
    try:  # a failed tool must not kill the live session; the agent speaks the error instead
        r = await DMS.request(method, path, **kw)
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        data = {"ok": False, "error": f"DMS unavailable ({type(e).__name__})"}
    return data, int((time.perf_counter() - t0) * 1000)
    # TODO(Phase 4): log_event(...) to Firestore and push {"type": "tool", ...} to the rep app


async def find_retailer(query: str, tool_context: ToolContext) -> dict:
    """Find a shop from spoken words: shop name, owner name or area. Returns up to 3 matches."""
    data, _ = await _call("GET", "/retailers/search", params={"q": query})
    return data


async def start_order(retailer_id: str, tool_context: ToolContext) -> dict:
    """Open or resume the draft order for a shop. Returns order_id, balance, credit limit, usual items."""
    data, _ = await _call("POST", "/orders", json={"retailer_id": retailer_id,
                                                  "rep_id": tool_context.state.get("rep_id")})
    tool_context.state["order_id"] = data["order_id"]
    tool_context.state["retailer_id"] = retailer_id
    return data


async def search_products(query: str, pack_hint: str = "", tool_context: ToolContext = None) -> dict:
    """Find catalogue items for a spoken product name. If ambiguous=true, ask ONE short question."""
    data, _ = await _call("GET", "/products/search", params={"q": query, "pack": pack_hint})
    return data


async def set_line(sku: str, quantity: float, unit: str, tool_context: ToolContext) -> dict:
    """Add a product line or change its quantity. unit is one of: carton, box, piece.
    Use the sku from search_products. Returns the line, stock status (ok/short/out), substitutes, issues."""
    data, _ = await _call("PUT", f"/orders/{tool_context.state['order_id']}/lines",
                          json={"sku": sku, "quantity": quantity, "unit": unit})
    return {k: data.get(k) for k in ("line", "stock", "substitutes", "issues")}


async def remove_line(sku: str, tool_context: ToolContext) -> dict:
    """Remove a product line from the current order."""
    data, _ = await _call("DELETE", f"/orders/{tool_context.state['order_id']}/lines/{sku}")
    return data


async def get_order_summary(tool_context: ToolContext) -> dict:
    """Get the read-back summary (lines, totals, offers, delivery date) and any rule issues."""
    data, _ = await _call("POST", f"/orders/{tool_context.state['order_id']}/evaluate")
    return data


async def confirm_readback(rep_said: str, tool_context: ToolContext) -> dict:
    """Record the rep's exact confirmation words after the read-back. Returns READY or PENDING_APPROVAL."""
    data, _ = await _call("POST", f"/orders/{tool_context.state['order_id']}/confirm", json={"rep_said": rep_said})
    return data


async def request_approval(type: str, reason: str, tool_context: ToolContext) -> dict:
    """Raise an approval request to the area manager. type: CREDIT_LIMIT, OVERDUE or DISCOUNT."""
    data, _ = await _call("POST", "/approvals", json={"order_id": tool_context.state["order_id"],
                                                      "type": type, "reason": reason})
    return data


async def place_order(tool_context: ToolContext) -> dict:
    """Place the current order. Only works after the rep confirmed the read-back and no approval is
    pending. Never tell the rep the order is placed unless this returns ok=true with an order_id."""
    data, _ = await _call("POST", f"/orders/{tool_context.state['order_id']}/place")
    return data


async def cancel_order(order_id: str, rep_said: str, tool_context: ToolContext) -> dict:
    """Undo a placed order within 2 minutes, after the rep clearly asks for it."""
    data, _ = await _call("POST", f"/orders/{order_id}/cancel", json={"rep_said": rep_said})
    return data


async def suggest_usual_items(retailer_id: str, tool_context: ToolContext) -> dict:
    """Suggest up to 3 items this shop usually buys, with usual quantity."""
    data, _ = await _call("GET", f"/retailers/{retailer_id}")
    return {"usual_items": data.get("usual_items", [])[:3]}

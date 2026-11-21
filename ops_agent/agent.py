"""Text Ops agent for managers, deployed to Agent Engine and registered in Gemini Enterprise (Phase 9)."""
import os

from google.adk.agents import Agent

# TODO(Phase 9): tools list_pending_approvals, decide_approval, orders_summary, order_status → DMS REST

root_agent = Agent(
    name="aadesh_ops",
    model=os.getenv("TEXT_MODEL", "gemini-3.5-flash"),
    instruction=(
        "You help FMCG area sales managers review Aadesh AI orders and approvals. "
        "Answer briefly, in the manager's language. Use tools for every fact; never invent orders."
    ),
    tools=[],
)

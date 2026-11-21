import os

from google.adk.agents import Agent
from .prompt import SYSTEM_PROMPT
from . import tools as t

root_agent = Agent(
    name="aadesh_voice",
    model=os.getenv("LIVE_MODEL", "gemini-3.8-live"),
    instruction=SYSTEM_PROMPT,
    tools=[t.find_retailer, t.start_order, t.search_products, t.set_line, t.remove_line,
           t.get_order_summary, t.confirm_readback, t.request_approval,
           t.place_order, t.cancel_order, t.suggest_usual_items],
)

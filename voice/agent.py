import os

from google.adk.agents import Agent

from .prompt import SYSTEM_PROMPT
from .tools import ALL

root_agent = Agent(
    name="aadesh_voice",
    model=os.getenv("LIVE_MODEL", "gemini-3.8-live"),
    instruction=SYSTEM_PROMPT,
    tools=ALL,
)

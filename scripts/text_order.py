"""Drive one order through the real voice server with typed turns, then print the DMS result.

uv run python scripts/text_order.py "Murugan Stores ka order" "10 box Parle-G 70 gram" "bas" "haan sahi hai"
Manager turns: "@approve <note>" / "@reject <note>" decide this session's pending approval on the DMS
and time how long the agent takes to announce it.
"""
import asyncio, json, sys, time, uuid

import httpx
import websockets

sys.stdout.reconfigure(encoding="utf-8")
VOICE, DMS = "ws://localhost:8080", "http://localhost:8081"
REP = __import__("os").environ.get("REP", "rep2")  # Delhi rep (manager mgr1/Anil); the voice server uses it as rep_id


async def listen(ws, t0: float) -> None:
    """Print tool lines and the agent's final words until the agent is idle."""
    agent, first = "", None
    while True:
        msg = await asyncio.wait_for(ws.recv(), 60)
        if isinstance(msg, bytes):
            first = first or time.perf_counter()
            continue
        m = json.loads(msg)
        if m["type"] == "tool":
            print(f"   [tool] {m['name']} {m['ms']}ms {m['status']}: {m['summary']}")
        elif m["type"] == "approval":
            print(f"   [banner] approval {m['status']}")
        elif m["type"] == "transcript" and m["role"] == "agent" and m["final"]:
            agent = m["text"]
        elif m["type"] == "turn_complete" and m.get("status") != "IN_PROGRESS":
            spoke = f", first audio {first - t0:.1f}s" if first else ""
            print(f"AGENT ({time.perf_counter() - t0:.1f}s{spoke}): {agent}")
            return


async def main(turns: list[str]):
    session = f"txt-{uuid.uuid4().hex[:6]}"
    async with websockets.connect(f"{VOICE}/ws/{REP}/{session}", max_size=None) as ws:
        for text in turns:
            if text.startswith(("@approve", "@reject")):
                decision, _, note = text[1:].partition(" ")
                order = httpx.get(f"{DMS}/orders", params={"session_id": session}).json()[-1]
                pending = httpx.get(f"{DMS}/approvals", params={"order_id": order["order_id"], "status": "PENDING"}).json()
                for a in pending:
                    httpx.post(f"{DMS}/approvals/{a['approval_id']}/decide",
                               json={"decision": decision.upper(), "note": note, "by": "mgr1"})
                print(f"\nMANAGER: {decision} {[a['type'] for a in pending]} note={note!r}")
            else:
                print(f"\nREP: {text}")
                await ws.send(json.dumps({"type": "text", "text": text}))
            await listen(ws, time.perf_counter())
        await ws.send(json.dumps({"type": "end"}))
    for o in httpx.get(f"{DMS}/orders", params={"session_id": session}).json():
        print(f"\nDMS: {o['order_id']} {o['retailer_id']} {o['status']} Rs {o['total']} "
              f"{[(line['sku'], line['boxes']) for line in o['lines']]} delivery {o['delivery_date']}")


asyncio.run(main(sys.argv[1:]))

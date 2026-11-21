"""Drive one order through the real voice server with typed turns, then print the DMS result.

uv run python scripts/text_order.py "Murugan Stores ka order" "10 box Parle-G 70 gram" "bas" "haan sahi hai"
"""
import asyncio, json, sys, time, uuid

import httpx
import websockets

sys.stdout.reconfigure(encoding="utf-8")
VOICE, DMS = "ws://localhost:8080", "http://localhost:8081"


async def main(turns: list[str]):
    session = f"txt-{uuid.uuid4().hex[:6]}"
    async with websockets.connect(f"{VOICE}/ws/rep4/{session}", max_size=None) as ws:
        for text in turns:
            print(f"\nREP: {text}")
            await ws.send(json.dumps({"type": "text", "text": text}))
            t0, agent = time.perf_counter(), ""
            while True:
                msg = await asyncio.wait_for(ws.recv(), 60)
                if isinstance(msg, bytes):
                    continue
                m = json.loads(msg)
                if m["type"] == "tool":
                    print(f"   [tool] {m['name']} {m['ms']}ms {m['status']}: {m['summary']}")
                elif m["type"] == "transcript" and m["role"] == "agent" and m["final"]:
                    agent = m["text"]
                elif m["type"] == "turn_complete" and m.get("status") != "IN_PROGRESS":
                    print(f"AGENT ({time.perf_counter() - t0:.1f}s): {agent}")
                    break
        await ws.send(json.dumps({"type": "end"}))
    for o in httpx.get(f"{DMS}/orders", params={"session_id": session}).json():
        print(f"\nDMS: {o['order_id']} {o['retailer_id']} {o['status']} Rs {o['total']} "
              f"{[(line['sku'], line['boxes']) for line in o['lines']]} delivery {o['delivery_date']}")


asyncio.run(main(sys.argv[1:]))

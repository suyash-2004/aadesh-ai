"""Phase 7: spoken Hindi/Tamil numbers and units must reach the DMS as the right digits.

uv run python scripts/number_check.py     (voice server on 8080, DMS on 8081)
Each case is one typed turn in a fresh session; the DMS line's boxes are the ground truth.
"""
import asyncio
import json
import sys
import uuid

import httpx
import websockets

sys.stdout.reconfigure(encoding="utf-8")
VOICE, DMS = "ws://localhost:8080", "http://localhost:8081"

CASES = [  # (what the rep says, sku, expected boxes)
    ("unnees dabba Parle-G 70 gram", "PARLEG-70G", 19),
    ("pachees box Maggi 70 gram", "MAGGI-70G", 25),
    ("chhattees dabba Good Day 60 gram", "GOODDAY-60G", 36),
    ("unchaas box Parle-G 70 gram", "PARLEG-70G", 49),
    ("ikkees dabba Monaco 75 gram", "MONACO-75G", 21),
    ("sattaees box Bourbon 60 gram", "BOURBON-60G", 27),
    ("unattees dabba Krackjack 60 gram", "KRACKJACK-60G", 29),
    ("taintees box Maggi 70 gram", "MAGGI-70G", 33),
    ("saintalis dabba Parle-G 70 gram", "PARLEG-70G", 47),
    ("pachpan dabba Parle-G 70 gram", "PARLEG-70G", 55),
    ("battees box Good Day 60 gram", "GOODDAY-60G", 32),
    ("athhattar dabba Parle-G 70 gram", "PARLEG-70G", 78),
    ("aath peti Maggi 70 gram", "MAGGI-70G", 96),
    ("dedh peti Maggi 70 gram", "MAGGI-70G", 18),
    ("dhai peti Parle-G 70 gram", "PARLEG-70G", 60),
    ("sawa do peti Maggi 70 gram", "MAGGI-70G", 27),
    ("paune do peti Maggi 70 gram", "MAGGI-70G", 21),
    ("aadha peti Maggi 70 gram", "MAGGI-70G", 6),
    ("do darjan packet Parle-G 70 gram", "PARLEG-70G", 2),
    ("Maggi 70 gram patthu box", "MAGGI-70G", 10),
    ("Parle-G 70 gram moonu petti", "PARLEG-70G", 3),
    ("Good Day 60 gram iruvadhu box podunga", "GOODDAY-60G", 20),
]


async def idle(ws) -> None:
    while True:
        msg = await asyncio.wait_for(ws.recv(), 60)
        if isinstance(msg, str) and (m := json.loads(msg))["type"] == "turn_complete" and m.get("status") != "IN_PROGRESS":
            return


async def run(phrase: str) -> dict:
    session = f"num-{uuid.uuid4().hex[:6]}"
    async with websockets.connect(f"{VOICE}/ws/rep4/{session}", max_size=None) as ws:
        await ws.send(json.dumps({"type": "text", "text": f"Murugan Stores ka order. {phrase}"}))
        await idle(ws)
        await ws.send(json.dumps({"type": "end"}))
    orders = httpx.get(f"{DMS}/orders", params={"session_id": session}).json()
    got = {line["sku"]: line["boxes"] for o in orders for line in o["lines"]}
    for o in orders:  # empty the resumed draft so the next case cannot pass on a stale line
        for line in o["lines"]:
            httpx.delete(f"{DMS}/orders/{o['order_id']}/lines/{line['sku']}")
    return got


async def main():
    ok = 0
    for phrase, sku, boxes in CASES:
        got = await run(phrase)
        hit = got.get(sku) == boxes
        ok += hit
        print(f"{'PASS' if hit else 'FAIL'}  {phrase!r}: want {sku}={boxes}, got {got}")
    print(f"\n{ok}/{len(CASES)} numbers correct")


asyncio.run(main())

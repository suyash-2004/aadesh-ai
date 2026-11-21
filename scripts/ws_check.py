"""Phase 3 check without a browser: text turn, then an audio turn made from the agent's own voice.

uv run python scripts/ws_check.py [ws://localhost:8080]
Prints transcripts and the latency from end of mic audio to first agent audio.
"""
import asyncio, json, sys, time, uuid

import numpy as np
import websockets

sys.stdout.reconfigure(encoding="utf-8")
BASE = sys.argv[1] if len(sys.argv) > 1 else "ws://localhost:8080"


async def turn(ws, after_send_t: float | None = None) -> tuple[bytes, float | None]:
    """Collect agent audio until an IDLE turn_complete. Returns audio and first-audio latency in ms."""
    audio, first = bytearray(), None
    while True:
        msg = await asyncio.wait_for(ws.recv(), 30)
        if isinstance(msg, bytes):
            if first is None and after_send_t is not None:
                first = (time.perf_counter() - after_send_t) * 1000
            audio += msg
            continue
        m = json.loads(msg)
        if m["type"] == "transcript":
            print(f"  [{m['role']}] {m['text']}")
        elif m["type"] == "turn_complete" and m.get("status") != "IN_PROGRESS":
            return bytes(audio), first


async def main():
    async with websockets.connect(f"{BASE}/ws/check/{uuid.uuid4().hex[:8]}", max_size=None) as ws:
        print("text turn:")
        await ws.send(json.dumps({"type": "text", "text": "Namaste! Mujhe ek line mein batao, aap kaun ho?"}))
        reply, _ = await turn(ws)
        assert reply, "no agent audio for text turn"
        print(f"  got {len(reply) / 48000:.1f}s of 24 kHz audio")

        # reuse that speech as mic input: 24 kHz -> 16 kHz, 40 ms chunks at real-time pace
        pcm24 = np.frombuffer(reply, dtype=np.int16).astype(np.float32)
        pcm16 = np.interp(np.arange(0, len(pcm24), 1.5), np.arange(len(pcm24)), pcm24).astype(np.int16)
        pcm16 = np.concatenate([pcm16, np.zeros(16000, np.int16)])  # 1 s silence so VAD ends the turn
        print("audio turn:")
        speech_end = None
        for i in range(0, len(pcm16), 640):
            await ws.send(pcm16[i:i + 640].tobytes())
            if i >= len(pcm16) - 16000 and speech_end is None:
                speech_end = time.perf_counter()
            await asyncio.sleep(0.04)
        _, latency = await turn(ws, speech_end)
        print(f"  latency end-of-speech -> first audio: {latency:.0f} ms" if latency else "  no audio reply")
        await ws.send(json.dumps({"type": "end"}))


asyncio.run(main())

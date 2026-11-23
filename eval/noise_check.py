"""Phase 7 quick check: 10 spoken orders with market noise at a target SNR, line accuracy from the DMS.

uv run python eval/noise_check.py [--snr 10] [--noise eval/noise/market.wav] [--tamil]
Voice server on 8080, DMS on 8081. Rep speech is Gemini-voiced (eval/tts.py). Noise: your phone recording at
eval/noise/market.wav if present, else a synthetic stand-in (crowd babble + traffic rumble), built once.
--tamil runs one Tamil-English order end to end (through read-back, yes and place) instead.
"""
import argparse
import asyncio
import json
import sys
import uuid
from pathlib import Path

import httpx
import numpy as np
import soundfile as sf
import websockets

sys.path.insert(0, str(Path(__file__).parent))
from tts import speak

sys.stdout.reconfigure(encoding="utf-8")
VOICE, DMS = "ws://localhost:8080", "http://localhost:8081"
NOISE_DIR = Path(__file__).parent / "noise"
PTT = False  # --ptt: hold-to-talk like the rep app's noisy-shop mode (audio only while "held")

ORDERS = [  # (what the rep says after naming the shop, {sku: boxes})
    ("das dabba Parle-G seventy gram, aur paanch box Maggi seventy gram", {"PARLEG-70G": 10, "MAGGI-70G": 5}),
    ("chhe box Good Day sixty gram, teen box Bourbon sixty gram", {"GOODDAY-60G": 6, "BOURBON-60G": 3}),
    ("do peti Maggi seventy gram aur chaar box Monaco seventy five gram", {"MAGGI-70G": 24, "MONACO-75G": 4}),
    ("baarah dabba Lux sau gram, aur aath dabba Vim one fifty five gram", {"LUX-100G": 12, "VIM-155G": 8}),
    ("paanch box Ariel ek kilo, do box Tide ek kilo", {"ARIEL-1KG": 5, "TIDE-1KG": 2}),
    ("pandrah box Parle-G seventy gram, das box Krackjack sixty gram", {"PARLEG-70G": 15, "KRACKJACK-60G": 10}),
    ("teen box Dove sau gram, aur ek peti Lux sau gram", {"DOVE-100G": 3, "LUX-100G": 12}),
    ("bees dabba Maggi seventy gram, aur chaar box Rin ek kilo", {"MAGGI-70G": 20, "RIN-1KG": 4}),
    ("dedh peti Parle-G seventy gram", {"PARLEG-70G": 36}),
    ("saat box Marie Gold one twenty gram aur paanch box Good Day do sau gram", {"MARIE-120G": 7, "GOODDAY-200G": 5}),
]
TAMIL = ("Murugan Stores order. Parle-G seventy gram patthu box venum, Maggi seventy gram anju box podunga.",
         {"PARLEG-70G": 10, "MAGGI-70G": 5})


async def noise_bed() -> np.ndarray:
    real = NOISE_DIR / "market.wav"
    if real.exists():
        n, sr = sf.read(real, dtype="float32", always_2d=True)
        n = n.mean(axis=1)
        return np.interp(np.arange(0, len(n), sr / 16000), np.arange(len(n)), n).astype(np.float32) if sr != 16000 else n
    fake = NOISE_DIR / "synthetic_market.wav"
    if not fake.exists():  # ponytail: synthetic stand-in; replace with a real phone recording (PRD noise plan)
        chatter = ["Bhaiya, tamatar kitne ka diya? Chalo chalo, jaldi karo.", "Arre sunna, do kilo aloo dena, aur dhaniya bhi.",
                   "Anna, oru kilo vengayam kudunga, evvalavu?", "Yeh wala bahut accha hai madam, le jao, sasta hai."]
        clips = [await speak(t, v) for t, v in zip(chatter, ["Charon", "Aoede", "Fenrir", "Leda"])]
        bed = np.zeros(16000 * 30, np.float32)
        rng = np.random.default_rng(7)
        for i in range(160):  # ~8 voices at once at random offsets/levels: a crowd, not one clear talker
            c = clips[i % 4] * rng.uniform(0.3, 1.0)
            at = rng.integers(0, len(bed) - len(c))
            bed[at:at + len(c)] += c
        bed = np.convolve(bed, np.ones(4) / 4, "same").astype(np.float32)  # muffle: distant voices lose highs
        rumble = np.cumsum(rng.standard_normal(len(bed))).astype(np.float32)  # brown noise = traffic rumble
        rumble -= np.convolve(rumble, np.ones(1600) / 1600, "same")
        bed += 0.5 * rumble / (np.abs(rumble).max() + 1e-9) * np.abs(bed).max()
        NOISE_DIR.mkdir(exist_ok=True)
        sf.write(fake, bed / np.abs(bed).max() * 0.8, 16000, subtype="PCM_16")
    return sf.read(fake, dtype="float32")[0]


class Mic:
    """Open mic: noise bed streams nonstop at real-time pace; speech is added on top when the rep talks."""

    def __init__(self, ws, bed: np.ndarray | None, at: int):
        self.ws, self.bed, self.pos, self.gain, self.queue = ws, bed, at, None, np.zeros(0, np.float32)

    pressed = False
    held = 0  # chunks left to send while the button is "held" (speech + 250 ms tail)

    def talk(self, speech: np.ndarray, snr: float | None) -> None:
        if self.bed is not None and self.gain is None:  # noise level fixed from the first utterance
            self.gain = np.sqrt(np.mean(speech ** 2) / ((np.mean(self.bed ** 2) + 1e-12) * 10 ** (snr / 10)))
        self.queue = np.concatenate([self.queue, speech])
        self.held = len(self.queue) // 640 + 7

    async def run(self) -> None:
        while True:
            if PTT and self.held == 0:
                await asyncio.sleep(0.04)
                continue
            if PTT and not self.pressed:  # press
                self.pressed = True
                await self.ws.send(json.dumps({"type": "activity_start"}))
            chunk = np.zeros(640, np.float32)
            if len(self.queue):
                take = self.queue[:640]
                chunk[:len(take)] += take
                self.queue = self.queue[640:]
            if self.bed is not None and self.gain is not None:
                idx = (self.pos + np.arange(640)) % len(self.bed)
                chunk += self.bed[idx] * self.gain
                self.pos += 640
            await self.ws.send((np.clip(chunk, -1, 1) * 32767).astype(np.int16).tobytes())
            if PTT:
                self.held -= 1
                if self.held == 0:  # release
                    self.pressed = False
                    await self.ws.send(json.dumps({"type": "activity_end"}))
            await asyncio.sleep(0.04)


async def say(ws, mic: Mic, speech: np.ndarray, snr) -> str | None:
    """Rep speaks into the open mic; wait for the agent to finish. Returns what the agent heard, None if no reply."""
    mic.talk(speech, snr)
    heard, agent = "", ""
    while True:
        try:
            msg = await asyncio.wait_for(ws.recv(), 20)
        except TimeoutError:
            print(f"   (no reply in 20 s; heard so far {heard.strip()!r})")
            return None
        if isinstance(msg, bytes):
            continue
        m = json.loads(msg)
        if m["type"] == "transcript" and m.get("final"):
            if m["role"] == "user":
                heard += " " + m["text"]
            else:
                agent = m["text"]
        elif m["type"] == "turn_complete" and m.get("status") != "IN_PROGRESS" and not len(mic.queue):
            print(f"   heard: {heard.strip()!r}")
            print(f"   agent: {agent!r}")
            return heard


def score(want: dict, got: dict) -> tuple[int, int]:
    """(correct lines, lines counted): a wrong or extra line counts against."""
    return sum(got.get(k) == v for k, v in want.items()), max(len(want), len(got))


async def order(turns: list[str], want: dict, bed, snr, at: int, rep="rep4") -> tuple[int, int, str]:
    session = f"noise-{uuid.uuid4().hex[:6]}"
    async with websockets.connect(f"{VOICE}/ws/{rep}/{session}{'?ptt=1' if PTT else ''}", max_size=None) as ws:
        mic = Mic(ws, None if snr is None else bed, at)
        sender = asyncio.create_task(mic.run())
        try:
            for t in turns:
                print(f" REP: {t}")
                if await say(ws, mic, await speak(t), snr) is None:  # a real rep would say it again
                    print("   rep repeats")
                    await say(ws, mic, await speak(t), snr)
        finally:
            sender.cancel()
        await ws.send(json.dumps({"type": "end"}))
    orders = httpx.get(f"{DMS}/orders", params={"session_id": session}).json()
    got = {line["sku"]: line["boxes"] for o in orders for line in o["lines"]}
    status = orders[-1]["status"] if orders else "NONE"
    for o in orders:
        if o["status"] == "DRAFT":  # empty the resumed draft so the next order starts clean
            for line in o["lines"]:
                httpx.delete(f"{DMS}/orders/{o['order_id']}/lines/{line['sku']}")
    c, n = score(want, got)
    print(f" => {c}/{n} lines, status {status}, got {got}\n")
    return c, n, status


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snr", type=float, default=10, help="dB; use --clean for no noise")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--tamil", action="store_true")
    ap.add_argument("--ptt", action="store_true", help="hold-to-talk mode")
    a = ap.parse_args()
    global PTT
    PTT = a.ptt
    snr = None if a.clean else a.snr
    bed = await noise_bed()
    if a.tamil:
        c, n, status = await order([TAMIL[0], "Bas, avlo dhaan", "Aamam, sari, podunga"], TAMIL[1], bed, snr, 0)
        print(f"Tamil-English order: {c}/{n} lines, {status}")
        return
    total = [0, 0]
    for i, (text, want) in enumerate(ORDERS):
        c, n, _ = await order([f"Murugan Stores ka order. {text}", "Bas itna hi"], want, bed, snr, i * 40000)
        total[0] += c
        total[1] += n
    print(f"Line accuracy at {'clean' if snr is None else f'{snr:g} dB SNR'}: {total[0]}/{total[1]} = "
          f"{100 * total[0] / total[1]:.0f}%")


asyncio.run(main())

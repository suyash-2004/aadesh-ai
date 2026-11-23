"""Phase 7: render the same agent lines in a few prebuilt voices so a human can pick the most natural one.

uv run python scripts/voice_samples.py     -> eval/voices/<voice>.wav (Hinglish line, then Tamil-English line)
Pick one, then run the voice server with VOICE_NAME=<voice> (default Kore).
"""
import asyncio
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent.parent / "eval"))
from tts import _speak

sys.stdout.reconfigure(encoding="utf-8")
VOICES = ["Kore", "Aoede", "Leda", "Puck", "Charon"]
LINES = ["Gupta Kirana ke liye 10 box Parle-G aur 8 carton Maggi. Total 42,800 rupaye, delivery kal. Sahi hai?",
         "Sari anna, 10 box Parle-G add pannitten. Oru box free irukku. Vera enna venum?"]
OUT = Path(__file__).parent.parent / "eval" / "voices"


async def main():
    OUT.mkdir(exist_ok=True)
    for v in VOICES:
        parts = []
        for line in LINES:
            audio, _ = await _speak(line, v)
            parts += [audio, np.zeros(8000, np.float32)]
        sf.write(OUT / f"{v}.wav", np.concatenate(parts), 16000, subtype="PCM_16")
        print(f"eval/voices/{v}.wav")


asyncio.run(main())

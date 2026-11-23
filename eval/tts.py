"""Turn a rep line into 16 kHz mic audio using Gemini Live as the speaker (cached in eval/audio/tts/).

ponytail: synthetic speech stands in for recorded reps; Phase 8 swaps in real recordings where we have them.
"""
import asyncio
import hashlib
import os
from pathlib import Path

import numpy as np
import soundfile as sf
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
CACHE = Path(__file__).parent / "audio" / "tts"
SAY = ("You are a text-to-speech engine for an Indian field sales rep. Read the user's text aloud exactly as "
       "written, naturally, at normal speaking speed, with an Indian accent. Do not add, answer or translate anything.")
client = genai.Client(vertexai=True, project=os.environ["GOOGLE_CLOUD_PROJECT"],
                      location=os.environ["GOOGLE_CLOUD_LOCATION"])


async def _speak(text: str, voice: str) -> tuple[np.ndarray, str]:
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"], system_instruction=SAY,
        output_audio_transcription=types.AudioTranscriptionConfig(),
        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice))))
    pcm, said = bytearray(), ""
    async with client.aio.live.connect(model=os.getenv("LIVE_MODEL", "gemini-3.8-live"), config=config) as s:
        await s.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=text)]), turn_complete=True)
        async for msg in s.receive():
            sc = msg.server_content
            if msg.data:
                pcm += msg.data
            if sc and sc.output_transcription and sc.output_transcription.text:
                said += sc.output_transcription.text
            if sc and sc.turn_complete:
                break
    a24 = np.frombuffer(bytes(pcm), np.int16).astype(np.float32)
    a16 = np.interp(np.arange(0, len(a24), 1.5), np.arange(len(a24)), a24)  # 24 kHz -> 16 kHz
    return (a16 / 32768).astype(np.float32), said.strip()


async def speak(text: str, voice: str = "Puck") -> np.ndarray:
    """Float32 16 kHz mono speech for text, cached by text+voice."""
    path = CACHE / f"{hashlib.sha1(f'{voice}|{text}'.encode()).hexdigest()[:12]}.wav"
    if not path.exists():
        audio, said = await _speak(text, voice)
        CACHE.mkdir(parents=True, exist_ok=True)
        sf.write(path, audio, 16000, subtype="PCM_16")
        print(f"   tts [{voice}] {text!r} -> heard {said!r}")
    return sf.read(path, dtype="float32")[0]


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(len(asyncio.run(speak(sys.argv[1]))) / 16000, "s")

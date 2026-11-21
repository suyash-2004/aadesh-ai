"""Phase 0 smoke test: Gemini 3.8 Live should print a short Hindi reply."""
from dotenv import load_dotenv

load_dotenv()
import asyncio, os, sys
from google import genai

sys.stdout.reconfigure(encoding="utf-8")  # Windows console defaults to cp1252; reply is Devanagari
from google.genai import types

client = genai.Client(vertexai=True,
                      project=os.environ["GOOGLE_CLOUD_PROJECT"],
                      location=os.environ["GOOGLE_CLOUD_LOCATION"])

async def main():
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )
    async with client.aio.live.connect(model="gemini-3.8-live", config=config) as s:
        await s.send_client_content(
            turns=types.Content(role="user", parts=[types.Part(
                text="Namaste! Ek line mein apna parichay do.")]),
            turn_complete=True)
        async for msg in s.receive():
            sc = msg.server_content
            if sc and sc.output_transcription:
                print(sc.output_transcription.text, end="")
            if sc and sc.turn_complete:
                break

asyncio.run(main())

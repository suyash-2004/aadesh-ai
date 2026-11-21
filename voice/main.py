"""Voice server: browser WebSocket <-> ADK run_live <-> Gemini 3.8 Live. Phase 3 of docs/BUILD_PLAN.md."""
import asyncio, json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.genai import types
from .agent import root_agent

APP = "aadesh"
sessions = InMemorySessionService()
runner = Runner(app_name=APP, agent=root_agent, session_service=sessions)
app = FastAPI()

RUN_CONFIG = RunConfig(
    streaming_mode=StreamingMode.BIDI,
    response_modalities=["AUDIO"],
    input_audio_transcription=types.AudioTranscriptionConfig(),
    output_audio_transcription=types.AudioTranscriptionConfig(),
    session_resumption=types.SessionResumptionConfig(),
    speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore"))),
)

@app.websocket("/ws/{rep_id}/{session_id}")
async def ws(websocket: WebSocket, rep_id: str, session_id: str):
    await websocket.accept()
    s = await sessions.get_session(app_name=APP, user_id=rep_id, session_id=session_id)
    if not s:
        await sessions.create_session(app_name=APP, user_id=rep_id,
                                      session_id=session_id, state={"rep_id": rep_id})
    queue = LiveRequestQueue()

    async def upstream():
        while True:
            msg = await websocket.receive()
            if msg.get("bytes"):
                queue.send_realtime(types.Blob(data=msg["bytes"],
                                               mime_type="audio/pcm;rate=16000"))
            elif msg.get("text"):
                data = json.loads(msg["text"])
                if data["type"] == "text":
                    queue.send_content(types.Content(role="user",
                                       parts=[types.Part(text=data["text"])]))
                elif data["type"] == "end":
                    return

    async def downstream():
        async for ev in runner.run_live(user_id=rep_id, session_id=session_id,
                                        live_request_queue=queue, run_config=RUN_CONFIG):
            if ev.content and ev.content.parts:
                for p in ev.content.parts:
                    if p.inline_data and p.inline_data.data:
                        await websocket.send_bytes(p.inline_data.data)   # 24 kHz PCM
            if ev.input_transcription and ev.input_transcription.text:
                await websocket.send_text(json.dumps({"type": "transcript", "role": "user",
                    "text": ev.input_transcription.text}))
            if ev.output_transcription and ev.output_transcription.text:
                await websocket.send_text(json.dumps({"type": "transcript", "role": "agent",
                    "text": ev.output_transcription.text}))
            if ev.interrupted:
                await websocket.send_text('{"type": "interrupted"}')
            if ev.turn_complete:
                await websocket.send_text('{"type": "turn_complete"}')

    try:
        await asyncio.gather(upstream(), downstream())
    except WebSocketDisconnect:
        pass
    finally:
        queue.close()

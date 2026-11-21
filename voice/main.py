"""Voice server: browser WebSocket <-> ADK run_live <-> Gemini 3.8 Live. Phase 3 of docs/BUILD_PLAN.md."""
from dotenv import load_dotenv

load_dotenv()

import asyncio, json, logging
from fastapi import FastAPI, WebSocket
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.genai import types
from . import tools
from .agent import root_agent

log = logging.getLogger("voice")
logging.basicConfig(level=logging.INFO)

APP = "aadesh"
sessions = InMemorySessionService()  # ponytail: in-memory, lost on restart; Firestore-backed when multi-instance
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


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "service": "voice"}


@app.websocket("/ws/{rep_id}/{session_id}")
async def ws(websocket: WebSocket, rep_id: str, session_id: str):
    await websocket.accept()
    if not await sessions.get_session(app_name=APP, user_id=rep_id, session_id=session_id):
        await sessions.create_session(app_name=APP, user_id=rep_id,
                                      session_id=session_id, state={"rep_id": rep_id})
    queue = LiveRequestQueue()

    async def upstream():
        while True:
            msg = await websocket.receive()
            if msg["type"] == "websocket.disconnect":
                return
            if msg.get("bytes"):
                queue.send_realtime(types.Blob(data=msg["bytes"], mime_type="audio/pcm;rate=16000"))
            elif msg.get("text"):
                data = json.loads(msg["text"])
                if data["type"] == "text":
                    tools.rep_turns[session_id] = tools.rep_turns.get(session_id, 0) + 1
                    queue.send_content(types.Content(role="user", parts=[types.Part(text=data["text"])]))
                elif data["type"] == "latency":
                    log.info("latency session=%s ms=%s", session_id, data["ms"])  # Phase 8: store per session
                elif data["type"] == "end":
                    return

    async def send(obj: dict):
        await websocket.send_text(json.dumps(obj))

    tools.clients[session_id] = send  # tools push action-log lines and the draft card here
    tools.queues[session_id] = queue  # approval watcher speaks into the live session through this

    async def downstream():
        async for ev in runner.run_live(user_id=rep_id, session_id=session_id,
                                        live_request_queue=queue, run_config=RUN_CONFIG):
            if ev.content and ev.content.parts:
                for p in ev.content.parts:
                    if p.inline_data and p.inline_data.data:
                        await websocket.send_bytes(p.inline_data.data)  # 24 kHz PCM
            if ev.input_transcription and ev.input_transcription.finished:
                tools.rep_turns[session_id] = tools.rep_turns.get(session_id, 0) + 1
            if ev.input_transcription and ev.input_transcription.text:
                await send({"type": "transcript", "role": "user", "text": ev.input_transcription.text,
                            "final": bool(ev.input_transcription.finished)})
            if ev.output_transcription and ev.output_transcription.text:
                await send({"type": "transcript", "role": "agent", "text": ev.output_transcription.text,
                            "final": bool(ev.output_transcription.finished)})
            if ev.interrupted:
                await send({"type": "interrupted"})
            if ev.turn_complete:
                # newer Live models may take several turns per prompt; IN_PROGRESS means more is coming
                status = ev.interaction_status.value if ev.interaction_status else "IDLE"
                await send({"type": "turn_complete", "status": status})

    tasks = [asyncio.create_task(upstream()), asyncio.create_task(downstream())]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            if t.exception():
                log.error("session %s ended with error", session_id, exc_info=t.exception())
    finally:
        if tools.clients.get(session_id) is send:
            del tools.clients[session_id]
        if tools.queues.get(session_id) is queue:
            del tools.queues[session_id]  # stops the approval watcher
        queue.close()
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

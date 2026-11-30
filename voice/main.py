"""Voice server: browser WebSocket <-> ADK run_live <-> Gemini 3.8 Live. Phase 3 of docs/BUILD_PLAN.md."""
from dotenv import load_dotenv

load_dotenv()

import asyncio, os, json, logging
from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.responses import FileResponse, JSONResponse
from pathlib import Path
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.agents.live_request_queue import LiveRequestQueue
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.genai import types
from . import summary, tools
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
        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=os.getenv("VOICE_NAME", "Kore")))),
    # longer end-of-speech silence so shop chatter / a pause mid-order does not cut the rep off (Phase 7 knob)
    realtime_input_config=types.RealtimeInputConfig(automatic_activity_detection=types.AutomaticActivityDetection(
        silence_duration_ms=int(os.getenv("VAD_SILENCE_MS", "600")),
        # LOW: crowd chatter at 10 dB barged in and stalled the agent with HIGH (eval/noise_check.py, 22 Nov)
        start_of_speech_sensitivity=types.StartSensitivity[f"START_SENSITIVITY_{os.getenv('VAD_START', 'LOW')}"])),
)
# Hold-to-talk for noisy shops (?ptt=1): the rep's button marks start/end of speech, so crowd chatter can neither
# barge in nor keep a short "haan" from ending. Pressing while the agent talks still interrupts it.
PTT_CONFIG = RUN_CONFIG.model_copy(update={"realtime_input_config": types.RealtimeInputConfig(
    automatic_activity_detection=types.AutomaticActivityDetection(disabled=True))})


VOICES = ("Kore", "Aoede", "Leda", "Puck", "Charon")  # the rep app's Settings tab picks one (samples in web/public/voices)


def run_config(ptt: int, voice: str) -> RunConfig:
    base = PTT_CONFIG if ptt else RUN_CONFIG
    if voice not in VOICES:
        return base
    return base.model_copy(update={"speech_config": types.SpeechConfig(voice_config=types.VoiceConfig(
        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))})


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "service": "voice"}


# Screens read the DMS through here so the browser never talks to the DMS directly (it is private in Phase 9).
READABLE = ("approvals", "events", "sessions", "metrics/summary", "orders", "beats/", "reports/")


@app.get("/api/summary")
async def api_summary(rep_id: str = "", manager_id: str = ""):
    """Bonus: the day's facts from the DMS, worded by Gemini for rep + shop owner, or for the manager."""
    r = await tools.DMS.get("/reports/day", params={"rep_id": rep_id, "manager_id": manager_id})
    if r.status_code != 200:
        return JSONResponse(r.json(), status_code=r.status_code)
    try:
        return await summary.summarise(r.json(), ["rep", "shop"] if rep_id else ["manager"])
    except Exception as e:  # noqa: BLE001  screen shows the reason; facts stay readable via /api/reports/day
        log.error("summary failed: %s", e)
        raise HTTPException(502, f"summary failed: {e}")


@app.get("/api/{path:path}")
async def api_get(path: str, request: Request):
    if not path.startswith(READABLE):
        raise HTTPException(404)
    r = await tools.DMS.get(f"/{path}", params=dict(request.query_params))
    return JSONResponse(r.json(), status_code=r.status_code)


@app.post("/api/approvals/{approval_id}/decide")
async def api_decide(approval_id: str, request: Request):
    # ponytail: no manager login (PRD non-goal); Phase 9 adds the demo PIN from Secret Manager
    r = await tools.DMS.post(f"/approvals/{approval_id}/decide", json=await request.json())
    return JSONResponse(r.json(), status_code=r.status_code)


@app.websocket("/ws/{rep_id}/{session_id}")
async def ws(websocket: WebSocket, rep_id: str, session_id: str, ptt: int = 0, voice: str = ""):
    await websocket.accept()
    if not await sessions.get_session(app_name=APP, user_id=rep_id, session_id=session_id):
        await sessions.create_session(app_name=APP, user_id=rep_id,
                                      session_id=session_id, state={"rep_id": rep_id})
    queue = LiveRequestQueue()
    langs: set[str] = set()

    def event(kind: str, name: str, **fields) -> None:
        tools._spawn(tools.DMS.post("/events", json={"kind": kind, "name": name, "session_id": session_id, **fields}))

    def rep_said(text: str) -> None:  # kept for the end-of-day summary (voice/summary.py classifies these)
        if text.strip():
            event("transcript", "rep_said", rep_id=rep_id, args_summary=text.strip())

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
                    rep_said(data["text"])
                    tools.rep_turns[session_id] = tools.rep_turns.get(session_id, 0) + 1
                    queue.send_content(types.Content(role="user", parts=[types.Part(text=data["text"])]))
                elif data["type"] == "start" and data.get("retailer_id"):  # rep tapped a shop on the beat list
                    queue.send_content(types.Content(role="user", parts=[types.Part(text=(
                        f"[system event] The rep selected shop {data.get('shop', '')} "
                        f"(retailer_id {data['retailer_id']}). Call start_order with it and greet briefly."))]))
                elif data["type"] == "activity_start":  # hold-to-talk pressed
                    queue.send_activity_start()
                elif data["type"] == "activity_end":  # released (rep_turns is bumped by the finished transcript)
                    queue.send_activity_end()
                elif data["type"] == "latency":
                    log.info("latency session=%s ms=%s", session_id, data["ms"])
                    event("turn", "turn_latency", latency_ms=int(data["ms"]))
                elif data["type"] == "end":
                    return

    async def send(obj: dict):
        await websocket.send_text(json.dumps(obj))

    tools.clients[session_id] = send  # tools push action-log lines and the draft card here
    tools.queues[session_id] = queue  # approval watcher speaks into the live session through this

    async def downstream():
        heard: list[str] = []  # partial rep transcripts until the turn's final one
        async for ev in runner.run_live(user_id=rep_id, session_id=session_id,
                                        live_request_queue=queue, run_config=run_config(ptt, voice)):
            if ev.content and ev.content.parts:
                for p in ev.content.parts:
                    if p.inline_data and p.inline_data.data:
                        await websocket.send_bytes(p.inline_data.data)  # 24 kHz PCM
            if ev.input_transcription and ev.input_transcription.finished:
                rep_said(ev.input_transcription.text or "".join(heard))
                heard.clear()
                tools.rep_turns[session_id] = tools.rep_turns.get(session_id, 0) + 1
                lang = ev.input_transcription.language_code
                if lang and lang not in langs:
                    langs.add(lang)
                    event("system", "language", args_summary=lang)
            if ev.input_transcription and ev.input_transcription.text:
                if not ev.input_transcription.finished:
                    heard.append(ev.input_transcription.text)
                await send({"type": "transcript", "role": "user", "text": ev.input_transcription.text,
                            "final": bool(ev.input_transcription.finished),
                            "lang": ev.input_transcription.language_code})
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


# Cloud Run: one service serves the built web app too (same origin, so /ws and /api need no CORS).
WEB = (Path(__file__).parent.parent / "web" / "dist").resolve()
if WEB.is_dir():
    @app.get("/{path:path}")
    async def web(path: str):
        f = WEB / path
        return FileResponse(f if path and f.is_file() and WEB in f.resolve().parents else WEB / "index.html")

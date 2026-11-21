# Aadesh AI — Phased Build Plan

Source: Claude Docs, 16 Nov 2026.

## Overview

The build runs in 11 phases over 19 days (Tue 17 Nov to Sat 5 Dec), with Sun 6 Dec kept as buffer. The riskiest part, real-time voice on a phone, is proven by Sun 22 Nov, and the product can be demoed at every gate after that.

(Timeline diagram: see the day-by-day schedule at the end of this file.)

Phase 6 (frontends) runs alongside Phases 4 and 5. The rest run in order: start a phase only when the previous phase's "Done when" boxes are ticked.

### Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| Voice model | `gemini-3.8-live` on Agent Platform | Generally available and recommended; native audio, tools, barge-in |
| Agent framework | ADK (Python) bidi-streaming | Manages the live session, tool calls and resumption |
| Voice server | FastAPI on Cloud Run | WebSockets, 60-minute timeout, session affinity |
| Business system | Mock DMS, FastAPI on Cloud Run | Rules in plain code, behind a REST API |
| Data | Firestore (Native mode) | Real-time listeners keep every screen live |
| Web | React, Vite, TypeScript, Tailwind, Framer Motion on Firebase Hosting | Fast to build, smooth animations |
| Ops agent | ADK text agent on `gemini-3.5-flash`, deployed to Agent Engine, registered in Gemini Enterprise | Shows Gemini Enterprise depth |
| Search | RapidFuzz, jellyfish, indic-transliteration | Fuzzy, sound-alike and cross-script matching |
| Evaluation | Python, websockets, numpy, soundfile, ffmpeg | Replays recorded orders through the real system |

### Repo layout

```text
aadesh-ai/
├── dms/                  # mock distributor system (FastAPI)
│   ├── main.py  models.py  repo.py  search.py  rules.py  orders.py
│   ├── routes/
│   └── tests/
├── voice/                # voice server (FastAPI + ADK)
│   ├── main.py  agent.py  prompt.py  tools.py  bus.py  watcher.py
│   └── tests/
├── ops_agent/agent.py    # text agent for Gemini Enterprise
├── web/                  # React app: /rep /manager /ops /demo
│   ├── public/worklets/  # pcm-capture.js, pcm-player.js
│   └── src/
├── data/seed.py          # synthetic catalogue, shops, order history
├── eval/                 # scenarios, audio, harness, report
├── scripts/smoke_live.py
└── README.md
```

### How to use this plan

- Each phase has a goal, steps, deliverables and a "Done when" checklist. Tick the boxes as you go.
- Check the four gates in the schedule at the end. If a gate slips by more than a day, apply the cut list.
- The PRD holds the detailed requirements, data model and tool specs that these phases build.

## Phase 0: Setup (Tue 17 Nov)

**Goal:** every account, tool and repo is ready, and one line of Hindi comes back from Gemini 3.8 Live before any real code is written.

### Steps

1. **Register** on Hack2skill, form the team (1 to 4) and join the Discord server.
2. **Create a Google Cloud project**, for example `aadesh-demo`. Turn on billing with your own card or free trial until the $100 credits arrive, which only happens after shortlisting. Set budget alerts at $25, $50 and $75.
3. **Enable the APIs:**

   ```bash
   gcloud services enable aiplatform.googleapis.com run.googleapis.com \
     cloudbuild.googleapis.com artifactregistry.googleapis.com \
     firestore.googleapis.com secretmanager.googleapis.com \
     discoveryengine.googleapis.com logging.googleapis.com
   ```
4. **Create Firestore** in Native mode, in the same region you will use for Cloud Run:

   ```bash
   gcloud firestore databases create --location=$REGION
   ```
5. **Pick the region.** Open Agent Studio (formerly Vertex AI Studio), start a Live session with `gemini-3.8-live`, and speak some Hindi. Note which regions offer the model. Choose the one closest to India; Cloud Run and Firestore go there too. Write the choice in the README.
6. **Install local tools:** Python 3.12 with `uv`, Node 20 with `pnpm`, the gcloud CLI, the Firebase CLI and `ffmpeg`. Then log in:

   ```bash
   gcloud auth application-default login
   ```
7. **Create the repo** `aadesh-ai` on GitHub, using the layout in the overview. Add `ruff`, `prettier` and a `.env.example`.
8. **Install dependencies.**
   - Python: `google-adk`, `google-genai`, `fastapi`, `uvicorn[standard]`, `httpx`, `google-cloud-firestore`, `rapidfuzz`, `jellyfish`, `indic-transliteration`, `pydantic`, `numpy`, `websockets`, `pytest`
   - Web: `react`, `react-router-dom`, `vite`, `typescript`, `tailwindcss`, `framer-motion`, `firebase`, `recharts`
9. **Run the smoke test** `scripts/smoke_live.py`:

   ```python
   import asyncio, os
   from google import genai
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
   ```

   If your SDK version names the Agent Platform flag differently, follow Google's SDK migration guide.

### Deliverables

- A Cloud project with APIs, Firestore and budget alerts
- A repo skeleton pushed to GitHub
- A smoke test that prints a Hindi reply

### Done when

- [ ] The smoke test prints a reply in Hindi
- [ ] Budget alerts are set
- [ ] The region is chosen and written down
- [ ] The repo is pushed

## Phase 1: Idea submission (Tue 17 to Wed 18 Nov)

**Goal:** submit a strong idea within two days, to join the rolling shortlist early and unlock the $100 credits.

### Steps

1. **Fill the official template deck** (the idea-submission PPT). Use the PRD for content: problem, solution, user and setting, friction, action path, architecture, Gemini usage, demo plan, viability, roadmap and team.
2. **Use the four required headings word for word:** Target User & Setting, Operational Friction, Action Execution Path, Commercial Viability.
3. **Add the two diagrams** from the PRD: the core order flow and the system architecture.
4. **Name the stack plainly:** Gemini 3.8 Live, ADK bidi-streaming, Agent Platform, Agent Engine, Gemini Enterprise, Cloud Run, Firestore.
5. **Proofread,** export to PDF if the form asks for it, and submit on the Hack2skill dashboard. Save a screenshot of the confirmation.
6. **Publish LinkedIn post 1:** what you are building and why. Tag Google Cloud, YourStory and Hack2skill and use #BuildwithGemini.

### Deliverables

- A submitted idea deck
- LinkedIn post 1

### Done when

- [ ] The idea is submitted and the confirmation screenshot is saved
- [ ] LinkedIn post 1 is live

## Phase 2: Mock distributor backend, the DMS (Wed 18 to Fri 20 Nov)

**Goal:** a realistic fake distributor system, with data, search, rules, orders and approvals behind a REST API. Build this first, because every agent tool depends on it.

### Steps

1. **Write the seed data generator** `data/seed.py`:
   - **120 products** across about 12 brands and 10 categories (biscuits, noodles, detergent, soap, toothpaste, tea, drinks, snacks, oil, spices). Each has pack size, units per box, boxes per carton, MRP, price to retailer, aliases and substitutes.
   - **Aliases** in Latin, Devanagari and Tamil script, plus common mishearings ("megi", "मैगी", "maagi"). Draft them with Gemini once, offline, then check them by hand.
   - **Substitutes:** same category, price within 15%.
   - **60 shops** across Delhi NCR and Chennai beats. Credit limits from ₹20,000 to ₹1,50,000, a spread of unpaid balances, some bills overdue past 45 days, and spoken aliases ("Gupta ji ki dukaan").
   - **People:** 5 reps (3 Hindi, 2 Tamil) and 2 managers.
   - **Stock:** about 10% of items short or out of stock.
   - **4 offers,** for example "10 boxes Parle-G, get 1 free" and "5% off detergents above ₹5,000".
   - **90 days of order history,** used to work out each shop's usual items.
   - Write to Firestore with batch writes, and also save JSON fixtures for tests.
2. **Set up the FastAPI app** `dms/`: `main.py`, `models.py` (Pydantic), `repo.py` (Firestore access), `search.py`, `rules.py`, `orders.py`, and `routes/` for the endpoints in the PRD.
3. **Build product search** in `search.py`:

   ```python
   import re
   from rapidfuzz import fuzz
   import jellyfish
   from indic_transliteration import sanscript
   
   FILLER = {"wala", "vala", "waala", "ka", "ki", "ke", "packet", "dabba"}
   PACK = re.compile(r"(\d+(?:\.\d+)?)\s*(g|gm|gram|kg|ml|l|ltr|litre)")
   
   def normalise(q: str) -> str:
       q = q.strip().lower()
       if re.search(r"[ऀ-ॿ]", q):          # Devanagari
           q = sanscript.transliterate(q, sanscript.DEVANAGARI, sanscript.ITRANS).lower()
       if re.search(r"[஀-௿]", q):          # Tamil
           q = sanscript.transliterate(q, sanscript.TAMIL, sanscript.ITRANS).lower()
       return " ".join(w for w in q.split() if w not in FILLER)
   
   def score(query: str, product: dict) -> float:
       best = max(fuzz.WRatio(query, a) for a in product["aliases_norm"])
       if jellyfish.metaphone(query.split()[0]) == product["metaphone"]:
           best += 8                                   # sounds alike
       if (m := PACK.search(query)):
           best += 10 if m.group(0).replace(" ", "") in product["pack_norm"] else -15
       return best
   ```

   Return the top 5 with scores, plus `ambiguous: true` when the top two are within 10 points. Precompute `aliases_norm`, `metaphone` and `pack_norm` when seeding.
4. **Build shop search** the same way, over name, owner name, area and aliases.
5. **Build the rules engine** in `rules.py`. It is a pure function, `evaluate(order, retailer, stock, config) -> list[Issue]`, where each Issue has a `code`, a `severity` (INFO, CONFIRM, APPROVAL or BLOCK), a message and data:

   ```python
   def credit_rule(order, retailer, cfg):
       exposure = retailer.outstanding + order.total
       if exposure > retailer.credit_limit:
           return Issue(code="CREDIT_LIMIT", severity="APPROVAL",
                        data={"over_by": exposure - retailer.credit_limit,
                              "limit": retailer.credit_limit})
   
   def stock_rule(line, stock):
       if stock.available < line.boxes:
           return Issue(code="STOCK_SHORT" if stock.available else "STOCK_OUT",
                        severity="CONFIRM",
                        data={"available": stock.available, "sku": line.sku})
   ```

   Also add the overdue, extra-discount, unusual-quantity and duplicate rules, with thresholds read from the `config` collection.
6. **Build the order service** in `orders.py`: create draft; add or update a line (convert units to boxes, price it, apply offers); remove a line; evaluate; confirm (store the rep's exact words); place; cancel within the window. All state changes go through one function, `transition(order, to_state)`, which rejects illegal moves.
7. **Build approvals:** create, list and decide. When the manager approves and the order is waiting, the DMS **places the order itself**, so approval never depends on the voice session still being open. It then writes an event.
8. **Add the events endpoint** and a small helper that every service uses to log actions.
9. **Write tests** with `pytest` and the Firestore emulator (`gcloud emulators firestore start`):
   - 20 tricky search queries ("maggi chhota wala", "पारले जी", "surf 1 kg")
   - One test per rule
   - Every legal and illegal state change
10. **Run it locally:** `uvicorn dms.main:app --reload --port 8081`.

### Deliverables

- Seeded Firestore data and JSON fixtures
- A DMS REST API with search, rules, orders and approvals
- A test suite

### Done when

- [ ] 20 out of 20 search tests pass, including Devanagari and Tamil queries
- [ ] Every rule and state change has a passing test
- [ ] Local p95 response time is under 100 ms
- [ ] Seed data is loaded in Firestore

## Phase 3: Real-time voice core (Thu 19 to Sun 22 Nov)

**Goal:** talk to Gemini 3.8 Live from a phone browser and hear it reply, with interruptions and a latency number on screen, before adding any business logic. This phase proves the riskiest part early.

### Steps

1. **Build the voice server skeleton** `voice/main.py` with FastAPI and ADK bidi-streaming. It runs two tasks per connection: upstream (WebSocket to `LiveRequestQueue`) and downstream (`run_live()` events back to the WebSocket). The pattern follows ADK's custom-server guide ([ADK docs](https://adk.dev/live/custom-server/)):

   ```python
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
   ```

   Check the field names against your ADK version's event docs. If ADK does not yet support a `gemini-3.8-live` feature you need, use the Gen AI SDK's `client.aio.live.connect` directly as the fallback.
2. **Capture the mic in the browser.** Use an `AudioContext({ sampleRate: 16000 })`, so the browser resamples for you, and this AudioWorklet (`public/worklets/pcm-capture.js`) that sends 40 ms chunks plus a loudness value:

   ```js
   class PcmCapture extends AudioWorkletProcessor {
     constructor() { super(); this.buf = new Int16Array(640); this.i = 0; this.sum = 0; }
     process(inputs) {
       const ch = inputs[0][0];
       if (!ch) return true;
       for (let s = 0; s < ch.length; s++) {
         const v = Math.max(-1, Math.min(1, ch[s]));
         this.sum += v * v;
         this.buf[this.i++] = v < 0 ? v * 0x8000 : v * 0x7fff;
         if (this.i === this.buf.length) {
           this.port.postMessage({ pcm: this.buf.buffer.slice(0), rms: Math.sqrt(this.sum / this.i) });
           this.i = 0; this.sum = 0;
         }
       }
       return true;
     }
   }
   registerProcessor('pcm-capture', PcmCapture);
   ```

   Request the mic with `echoCancellation`, `noiseSuppression` and `autoGainControl` all set to true.
3. **Play agent audio** with a second `AudioContext({ sampleRate: 24000 })` and a player worklet (`pcm-player.js`) that keeps a queue and empties it on a `clear` message:

   ```js
   class PcmPlayer extends AudioWorkletProcessor {
     constructor() {
       super(); this.q = []; this.cur = null; this.pos = 0;
       this.port.onmessage = (e) => {
         if (e.data === 'clear') { this.q = []; this.cur = null; return; }
         this.q.push(new Int16Array(e.data));
       };
     }
     process(_, outputs) {
       const out = outputs[0][0];
       for (let i = 0; i < out.length; i++) {
         if (!this.cur || this.pos >= this.cur.length) { this.cur = this.q.shift() || null; this.pos = 0; }
         out[i] = this.cur ? this.cur[this.pos++] / 0x8000 : 0;
       }
       return true;
     }
   }
   registerProcessor('pcm-player', PcmPlayer);
   ```
4. **Write the `useVoiceSession` React hook:** open the WebSocket, send capture chunks as binary frames, push binary replies to the player, and on `interrupted` post `clear` to the player at once.
5. **Measure latency on the client.** When loudness stays under a threshold for 300 ms after speech, record `speechEnd = now - 300`. When the first agent audio chunk arrives after that, `latency = now - speechEnd`. Show it on the badge, and send `{type: "latency", ms}` to the server for logging.
6. **Turn on session resumption** (already in `RUN_CONFIG`). If the socket drops, the client reconnects with the same `session_id`.
7. **Test on a real phone over 4G.** Mic access needs HTTPS, so deploy a first build to Cloud Run (Phase 9 commands) or use a `cloudflared` tunnel.
8. **Record baseline latency** over 10 turns and write the p50 and p90 in the README.

### Deliverables

- A voice server that bridges the browser to Gemini 3.8 Live
- Capture and player worklets, and the `useVoiceSession` hook
- Baseline latency numbers

### Done when

- [ ] A Hindi conversation works on a phone over 4G
- [ ] Interrupting stops agent audio within about 200 ms
- [ ] The latency badge updates every turn
- [ ] Baseline p50 and p90 are recorded

## Phase 4: Agent brain, the ADK agent, tools and order workflow (Sun 22 to Wed 25 Nov)

**Goal:** the agent books a normal order from start to finish by voice, using the 11 tools against the DMS.

### Steps

1. **Write the tools** in `voice/tools.py`. Each tool is an async function. ADK builds the tool declaration from the type hints and docstring, so write clear docstrings. Shared state (`retailer_id`, `order_id`) lives in the session through `ToolContext`. Every tool times itself, logs an event, and pushes a `tool` message to the rep app:

   ```python
   import time, httpx
   from google.adk.tools import ToolContext
   from .bus import push_to_client, log_event   # per-session queue + Firestore events
   
   DMS = httpx.AsyncClient(base_url=DMS_URL, timeout=3.0)
   
   async def set_line(sku: str, quantity: float, unit: str, tool_context: ToolContext) -> dict:
       """Add a product line to the current order, or change its quantity.
       unit is one of: carton, box, piece. Use the sku returned by search_products.
       Returns the updated line, stock status (ok, short, out), substitutes and issues."""
       t0 = time.perf_counter()
       order_id = tool_context.state["order_id"]
       r = await DMS.put(f"/orders/{order_id}/lines",
                         json={"sku": sku, "quantity": quantity, "unit": unit})
       result = r.json()
       ms = int((time.perf_counter() - t0) * 1000)
       await log_event(tool_context, "set_line", {"sku": sku, "qty": quantity, "unit": unit}, result, ms)
       await push_to_client(tool_context, {"type": "order", "order": result["order"]})
       return {k: result[k] for k in ("line", "stock", "substitutes", "issues")}
   
   async def place_order(tool_context: ToolContext) -> dict:
       """Place the current order. Only works after the rep confirmed the read-back
       and no approval is pending. Never tell the rep the order is placed unless
       this returns ok=true with an order_id."""
       ...
   ```

   Keep tool results small: only the fields the agent needs to speak. Big results cost tokens on every turn.
2. **Write the system prompt** in `voice/prompt.py`. Keep it under about 900 words, because it is re-billed every turn:

   ```text
   You are Aadesh AI, a voice assistant that books orders for an FMCG field sales rep
   standing in a busy shop. You speak like a helpful back-office colleague.
   
   LANGUAGE
   - Reply in the same language mix the rep uses (Hinglish, Tamil-English, English).
   - Short sentences, 12 words or fewer. No lists longer than 3 items aloud.
   - In tool calls, always convert spoken numbers to digits ("dhai" = 2.5, "darjan" = 12).
   
   WORKFLOW
   1. Find the shop with find_retailer, then start_order. If unsure which shop, ask.
   2. For each item: search_products, then set_line. If the result is ambiguous,
      ask ONE short question naming the options.
   3. If stock is short or out, say what is available and offer the first substitute.
   4. When the rep is done, call get_order_summary and read it back briefly:
      shop, each line (quantity, unit, product), total, delivery date.
   5. Only when the rep clearly says yes, call confirm_readback with their exact words.
   6. If the result needs approval, tell the rep it is sent to the manager and they
      can move on. When a [system event] says it is approved or rejected, tell them.
   7. Otherwise call place_order and say the order number and delivery date.
   
   RULES
   - Never invent products, prices, stock or order numbers. Use tools for all facts.
   - Never say an order is placed until place_order returns ok=true.
   - If you did not hear a number or product clearly, ask again. Never guess.
   - When the rep corrects you, call set_line or remove_line for that line at once.
   - Speak every issue a tool returns, in one short sentence.
   ```
3. **Define the agent** in `voice/agent.py`:

   ```python
   from google.adk.agents import Agent
   from .prompt import SYSTEM_PROMPT
   from . import tools as t
   
   root_agent = Agent(
       name="aadesh_voice",
       model="gemini-3.8-live",
       instruction=SYSTEM_PROMPT,
       tools=[t.find_retailer, t.start_order, t.search_products, t.set_line, t.remove_line,
              t.get_order_summary, t.confirm_readback, t.request_approval,
              t.place_order, t.cancel_order, t.suggest_usual_items],
   )
   ```
4. **Handle async function calling.** Gemini 3.8 Live runs tools asynchronously (non-blocking) by default, and `behavior: BLOCKING` restores waiting ([model page](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-live)). Order tools must finish before the agent talks about the result. If your ADK version lets you set `behavior`, use BLOCKING for `set_line`, `confirm_readback` and `place_order`. If not, keep those tools under 300 ms and rely on the prompt rule. Test both.
5. **Push the draft card** to the rep app after every tool that changes the order, and write every tool call to the `events` collection for the action log.
6. **Run 5 happy-path orders by voice,** tweaking the prompt after each. Keep a `prompt_changes.md` log of what changed and why.

### Deliverables

- 11 tools, the system prompt and the agent definition
- Live draft-card updates and action-log events

### Done when

- [ ] 5 out of 5 happy-path voice orders are placed correctly
- [ ] Every tool call appears in the `events` collection with its time taken
- [ ] The draft card updates live as the rep speaks

## Phase 5: Exceptions, approvals and transaction safety (Wed 25 to Fri 27 Nov)

**Goal:** every exception in the PRD behaves as specified, and approvals flow cleanly between the agent, the manager and the DMS. This phase is what makes the demo "agentic" rather than a voice form.

### Steps

1. **Return rule issues from the tools.** `set_line`, `get_order_summary` and `confirm_readback` return the rules engine's issues. Add one line per issue code to the prompt so the agent knows how to speak it:

   | Issue code | What the agent says (Hinglish example) |
   | --- | --- |
   | STOCK\_SHORT | "Maggi sirf 6 carton hai. Baaki 2 Yippee se replace karun?" |
   | STOCK\_OUT | "Surf 1 kg abhi khatam hai. Ariel 1 kg chalega?" |
   | AMBIGUOUS | "Maggi 70 gram ya 280 gram?" |
   | ANOMALY | "500 carton? Pakka 500?" |
   | DUPLICATE | "Aaj subah bhi yahi order gaya tha. Phir se add karun?" |
   | CREDIT\_LIMIT | "Limit se ₹8,000 zyada ho raha hai. Manager ko approval bhej raha hoon." |
   | OVERDUE | "Purana bill 52 din se pending hai. Manager se override lena padega." |
   | DISCOUNT | "2% se zyada discount ke liye manager approval chahiye." |
2. **Add a confirmation guard in code.** `confirm_readback` receives the rep's exact words and checks them for a clear yes before the DMS moves the order to READY. The model alone cannot decide the order is confirmed:

   ```python
   YES = {"haan", "han", "haanji", "ha", "yes", "theek hai", "thik hai", "sahi hai",
          "kar do", "confirm", "done", "ok", "aama", "sari", "seri"}
   
   def is_clear_yes(words: str) -> bool:
       w = words.lower()
       return any(y in w for y in YES) and not any(n in w for n in ("nahi", "no", "ruko", "wait", "illa"))
   ```

   Tune the word lists with real Hindi and Tamil speakers in Phase 7.
3. **Build the approval round trip:**
   1. `confirm_readback` returns PENDING\_APPROVAL; the DMS creates the approval.
   2. The manager console shows it at once (Firestore listener) with a sound alert.
   3. The manager taps Approve or Reject. The DMS records it and, when approved, places the order itself.
   4. A watcher task in the voice server notices the decision and pushes a system message into the live session, so the agent announces it.

   ```python
   async def approval_watcher(order_id: str, queue: LiveRequestQueue, stop: asyncio.Event):
       seen = set()
       while not stop.is_set():
           for a in await dms_get(f"/approvals?order_id={order_id}"):
               if a["status"] != "PENDING" and a["approval_id"] not in seen:
                   seen.add(a["approval_id"])
                   text = (f"[system event] Approval {a['approval_id']} {a['status']} "
                           f"by {a['decided_by']}. Note: {a.get('note', '')}. "
                           f"Order status: {a['order_status']}, delivery {a.get('delivery_date', '')}.")
                   queue.send_content(types.Content(role="user", parts=[types.Part(text=text)]))
           await asyncio.sleep(1.5)
   ```

   Start it when an approval is raised; stop it when the session closes. If the rep has already left the session, the order is still placed and the event is logged.
4. **Handle rejection:** the system event carries the manager's note, and the prompt tells the agent to offer a smaller order or cash on delivery.
5. **Add undo:** `cancel_order` works within 2 minutes, only after a spoken confirmation. The rep app shows a countdown on the Undo button.
6. **Add duplicate and unusual-quantity checks** as CONFIRM issues: the agent asks, and the rep's answer decides.
7. **Handle unclear audio:** the prompt rule says "never guess a number". Test it by mumbling quantities in noise.
8. **Write 10 scripted exception scenarios** (stock short, stock out, ambiguous pack, unknown product, anomaly, duplicate, credit approve, credit reject, overdue, undo). Run each by hand first; Phase 8 automates them.

### Deliverables

- Issue-to-speech prompt rules and the code-level confirmation guard
- The approval watcher and the rejection and undo flows
- 10 scenario scripts

### Done when

- [ ] 10 out of 10 exception scenarios pass by hand
- [ ] The agent announces an approval within 5 s of the manager tapping
- [ ] A unit test proves `place_order` refuses without confirmation

## Phase 6: Frontends, the rep app, manager console and live ops dashboard (Mon 23 to Sun 29 Nov, in parallel)

**Goal:** three clean screens that make the agent's work visible at a glance. A teammate can build this alongside Phases 4 and 5; working solo, build it in evening slots.

### Steps

1. **Set up the app shell:** one Vite + React + TypeScript app with Tailwind, Framer Motion and React Router. Routes: `/rep`, `/manager`, `/ops` and `/demo`. Initialise the Firebase JS SDK for read-only Firestore listeners.
2. **Build the rep app** (`/rep`, designed for a 375 px phone screen):
   - `BeatList`: today's shops, with a red dot on shops over their limit
   - `MicButton`: large, glows while listening, shows connection state
   - `Captions`: rep bubbles on the right, agent bubbles on the left, plus a language chip
   - `DraftOrderCard`: lines animate in and out, short or out-of-stock badges, substitutes shown with an arrow
   - `LatencyBadge`: last turn time, green under 1 s, amber under 2 s, red above
   - `ApprovalBanner`: pending, approved or rejected
   - `PlacedScreen`: order number, total, delivery date, and Undo with a 2-minute countdown
   - A PWA manifest so it installs to the home screen
3. **Build the manager console** (`/manager`):
   - A live query: `approvals` where `status == "PENDING"`, ordered by `created_at`
   - `ApprovalCard`: shop, rep, order total, balance, limit, amount over, overdue days, last 3 payments, reason
   - Approve and Reject buttons with an optional note. They call the voice server's `/api/approvals/{id}/decide`, which forwards to the DMS, so the browser never talks to the DMS directly.
   - A short sound and a toast on every new request
4. **Build the ops dashboard** (`/ops`):
   - `SessionPicker` for the latest sessions
   - `EventTimeline`: tool calls with name, short summary and time taken; interruptions; approvals
   - Number tiles: orders today, automation rate, exceptions caught, p50 and p90 latency, cost per order, languages
   - A turn-latency line chart (Recharts) for the selected session
5. **Build the demo layout** (`/demo`): a phone frame on the left with the rep app, and the action log over the manager console on the right. This is the screen you record in Phase 10.
6. **Lock down Firestore:** rules allow reads for the demo screens and deny all writes from browsers. Only backend service accounts write.

### Deliverables

- Rep app, manager console, ops dashboard and demo layout
- Firestore security rules

### Done when

- [ ] All three screens update live during a voice order
- [ ] The `/demo` layout records cleanly at 1080p
- [ ] The rep app works one-handed on a real phone

## Phase 7: Languages and noise hardening (Sat 28 to Mon 30 Nov)

**Goal:** the same accuracy in Tamil-English and in a noisy shop as in a quiet room in Hinglish.

### Steps

1. **Language behaviour:** the prompt already says "mirror the rep's language". Test Hinglish, Tamil-English and Indian English switches mid-conversation. Try 3 or 4 prebuilt voices and keep the one that sounds most natural in both Hindi and Tamil.
2. **Tamil coverage:** with a native speaker, add Tamil-script aliases and spoken forms for the top 40 products, and collect Tamil unit and number words (for example, "petti" for box). Add them to the alias lists and the yes/no word lists.
3. **Tricky numbers:** Hindi numbers up to 100 are irregular (unnees 19, pachees 25, chhattees 36, unchaas 49). Add 20 number tests, and make sure tool arguments always carry digits.
4. **Noise:**
   - Record 10 minutes of real market and traffic noise on your phone.
   - Test orders at roughly 10 dB and 5 dB signal-to-noise.
   - Compare browser noise suppression on and off, and keep whichever scores better.
   - If your ADK version exposes voice activity settings (`realtime_input_config`), try a longer silence duration (500 to 700 ms) so shop chatter does not cut the rep off.
5. **Echo:** test speaker against headphones. If the agent keeps interrupting itself on speaker, use headphones in the demo and note it as a known limit.
6. **Real-user test:** 3 people, including one Tamil speaker, place 3 orders each. Write down every failure, fix aliases and prompt rules, and retest.

### Deliverables

- Tamil aliases and word lists, number tests, a recorded noise library
- A chosen voice and microphone settings
- A real-user test log

### Done when

- [ ] A Tamil-English order works end to end
- [ ] A quick 10-order check at about 10 dB noise reaches 80% line accuracy or better
- [ ] Every real-user failure has a fix or a known-limit note

## Phase 8: Evaluation harness and metrics (Sun 29 Nov to Tue 1 Dec)

**Goal:** real, repeatable numbers for the submission: accuracy, latency, exception handling, time saved and cost per order.

### Steps

1. **Write scenario files** in `eval/scenarios/*.yaml`:

   ```yaml
   id: hi_017
   language: hinglish
   noise_db: 10          # null for clean audio
   turns:
     - audio: audio/hi_017_t1.wav   # "Gupta Kirana ke liye 10 box Parle-G, 8 carton Maggi"
     - audio: audio/yes_haan.wav    # reply after the agent asks or reads back
   expect:
     retailer_id: R-014
     lines:
       - {sku: PARLEG-70G, boxes: 10}
       - {sku: MAGGI-70G, boxes: 96}
     final_status: PLACED
   ```
2. **Record the audio.** Use real voices for at least half (team and friends, with consent), recorded on phones, then convert:

   ```bash
   ffmpeg -i in.m4a -ac 1 -ar 16000 -sample_fmt s16 out.wav
   ```

   Generate the rest with Indian text-to-speech voices.
3. **Mix in noise** at a target signal-to-noise ratio, using `eval/mix_noise.py`:

   ```python
   import numpy as np, soundfile as sf
   
   def mix(speech_path, noise_path, snr_db, out_path):
       s, sr = sf.read(speech_path, dtype="float32")
       n, _ = sf.read(noise_path, dtype="float32")
       n = np.resize(n, s.shape)
       ps, pn = np.mean(s**2), np.mean(n**2) + 1e-12
       n *= np.sqrt(ps / (pn * 10 ** (snr_db / 10)))
       y = np.clip(s + n, -1, 1)
       sf.write(out_path, y, sr, subtype="PCM_16")
   ```
4. **Build the harness** `eval/run.py`. It acts as a fake rep app:
   1. Open `wss://.../ws/eval/{scenario_id}`.
   2. For each turn, stream the WAV at real-time pace in 40 ms chunks (`await asyncio.sleep(0.04)` between chunks), then 800 ms of silence.
   3. Wait for `turn_complete`, and record latency from the end of the audio to the first agent audio chunk.
   4. After the last turn, wait up to 10 s for the final state, then `GET /orders?session_id=...` from the DMS.
   5. Score against `expect` and write one row to `results.csv`.
5. **Log token usage.** In the voice server, read `usage_metadata` from ADK events and save it per session. The harness turns it into rupees using the published prices.
6. **Generate the report** `eval/report.py`: accuracy, completion rate, turns per order, latency p50 and p90, exception pass rate and cost per order, split by language and noise level. Output a Markdown table and one PNG chart for the deck and the dashboard.
7. **Run the baseline study:** time the same 10 orders typed into a plain HTML order form and spoken into Aadesh AI, with the same person, and report the median seconds and percentage saved.
8. **Fix, then run again:** sort failures by cause (misheard brand, wrong unit, missed correction, tool error), fix the top two, and rerun the full set.

### Deliverables

- 70 scenarios with audio, plus the harness and report scripts
- `results.csv`, a results table and a chart
- Baseline timing results

### Done when

- [ ] Every metric in the PRD has a measured value
- [ ] At least one fix-and-rerun round is complete
- [ ] The numbers are copied into the deck and the demo's closing card

## Phase 9: Deploy on Google Cloud and Gemini Enterprise integration (Tue 1 to Thu 3 Dec)

**Goal:** everything runs on Google Cloud, and managers can use the Ops agent inside Gemini Enterprise. This phase carries much of the 25% "Gemini Enterprise capability" score.

### Steps

1. **Deploy the DMS** privately, so only the voice server and the Ops agent can call it:

   ```bash
   gcloud run deploy aadesh-dms --source ./dms --region $REGION \
     --no-allow-unauthenticated --service-account dms-sa@$PROJECT.iam.gserviceaccount.com
   ```

   Grant the voice server's service account `roles/run.invoker` on it, and call it with an ID token from `google-auth`.
2. **Deploy the voice server** with a long timeout for WebSockets, session affinity, and one warm instance so the demo never hits a cold start:

   ```bash
   gcloud run deploy aadesh-voice --source ./voice --region $REGION \
     --timeout 3600 --session-affinity --min-instances 1 --allow-unauthenticated \
     --set-env-vars GOOGLE_GENAI_USE_VERTEXAI=TRUE,GOOGLE_CLOUD_PROJECT=$PROJECT,GOOGLE_CLOUD_LOCATION=$MODEL_REGION,DMS_URL=$DMS_URL
   ```

   Set `--min-instances 0` again after recording, to save credits.
3. **Deploy the web app** to Firebase Hosting: `pnpm build && firebase deploy --only hosting`.
4. **Store secrets** (the demo PIN for the manager console, any tokens) in Secret Manager, never in code.
5. **Build the Ops agent** in `ops_agent/agent.py`: a text ADK agent on `gemini-3.5-flash`, with 4 tools that call the DMS:
   - `list_pending_approvals(manager_id)`
   - `decide_approval(approval_id, decision, note)`
   - `orders_summary(date, rep_id=None)`
   - `order_status(order_id)`

   Test it locally with `adk web`.
6. **Deploy the Ops agent to Agent Engine** with the ADK CLI, for example `adk deploy agent_engine --project $PROJECT --region $REGION --staging_bucket gs://$BUCKET ops_agent`. Flags change between versions, so check `adk deploy agent_engine --help`.
7. **Register it in Gemini Enterprise** ([Google guide](https://docs.cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent)):
   1. In the console, open Gemini Enterprise and select your app.
   2. Go to Agents, then Add agents, then "Custom agent via Agent Engine".
   3. Enter a name, a clear description (the model uses it to decide when to call the agent), and the resource path `projects/PROJECT_ID/locations/LOCATION/reasoningEngines/ADK_RESOURCE_ID`.
   4. You need the Discovery Engine Admin role. Give the Discovery Engine service account the Vertex AI User and Vertex AI Viewer roles. The agent and the Gemini Enterprise app must be in the same project.

   If the hackathon gives you no Gemini Enterprise app, show the Ops agent in the Agent Engine playground instead, and say so in the submission.
8. **Set up monitoring:** a Cloud Logging view filtered to the two services, and a check that budget alerts still fire.
9. **Test end to end** on the deployed URLs, from a phone on 4G, in a noisy place.

### Deliverables

- DMS and voice server on Cloud Run, and the web app on Firebase Hosting
- The Ops agent on Agent Engine, registered in Gemini Enterprise

### Done when

- [ ] The full demo works from a phone on the deployed URLs
- [ ] The Ops agent answers "which orders need my approval?" inside Gemini Enterprise, or the fallback is documented
- [ ] Total spend is under $60

## Phase 10: Demo video, submission and LinkedIn posts (Thu 3 to Sat 5 Dec; Sun 6 Dec is buffer)

**Goal:** a demo video under 2 minutes that ticks every required box, and a complete submission a day before the deadline.

### Steps

1. **Lock the script** from the hackathon brief's demo table, and rehearse it 3 times end to end on the deployed system.
2. **Set up recording:**
   - OBS at 1080p, capturing the `/demo` split-screen route
   - Mirror the phone with `scrcpy` (Android), or use Chrome's device mode on a laptop
   - Play market noise from a separate speaker at a fixed level, and keep the rep speaking into the phone
   - Capture system audio so the agent's voice is recorded cleanly
   - Warm up the voice server (`--min-instances 1`) and run one throwaway order first
3. **Record at least 5 takes,** and keep the best one. Re-record any take where latency spikes, rather than editing it out.
4. **Edit** in CapCut or DaVinci Resolve:
   - English subtitles for every Hinglish and Tamil line
   - Gentle zooms on the interruption, the approval and the action log
   - Keep the latency badge visible; never cut the time between a question and its answer
   - A closing card with your measured numbers, and the line "Built on Gemini 3.8 Live and ADK on Gemini Enterprise Agent Platform"
   - Total length under 2:00
5. **Prepare the submission package:**
   - The prototype URL
   - A GitHub repo with a README: problem, architecture picture, setup steps, evaluation results, known limits
   - The demo video link (unlisted YouTube or Google Drive with view access)
   - The idea deck, updated with real numbers
6. **Submit by Saturday evening** on the Hack2skill dashboard, and save a screenshot.
7. **Follow the LinkedIn plan** (10% of the score). Every post tags Google Cloud, YourStory and Hack2skill, with #BuildwithGemini:

   | Date | Post |
   | --- | --- |
   | Wed 18 Nov | The idea: why field sales needs voice in Indian languages |
   | Mon 23 Nov | A 20-second clip of the first Hinglish voice order |
   | Sun 29 Nov | Exceptions and manager approval, with the action log |
   | Sat 5 Dec | The final demo video and measured results |

### Deliverables

- The final demo video
- The submission package, submitted
- Four LinkedIn posts

### Done when

- [ ] Submitted by Sat 5 Dec, with a confirmation screenshot
- [ ] The video is under 2:00 and shows every required item
- [ ] All four LinkedIn posts are live

## Day-by-day schedule, cut list and risk plan

The schedule assumes weekday evenings (about 3 hours) and full weekend days, which fits a full-time job. Four gates decide whether to cut scope.

### Day by day

| Date | Focus | Gate or deliverable |
| --- | --- | --- |
| Tue 17 Nov | Phase 0 setup; start the idea deck | Smoke test speaks Hindi |
| Wed 18 Nov | Phase 1 submit idea; LinkedIn post 1; start seed data | Idea submitted |
| Thu 19 Nov | Phase 2 search and rules; Phase 3 server skeleton |  |
| Fri 20 Nov | Explainer session; Phase 2 orders, approvals, tests | DMS tests pass |
| Sat 21 Nov | Phase 3 browser audio and voice server, full day |  |
| Sun 22 Nov | Phase 3 phone test and latency baseline; start Phase 4 tools | **Gate 1: voice works on a phone** |
| Mon 23 Nov | Phase 4 tools and prompt; Phase 6 app shell; LinkedIn post 2 |  |
| Tue 24 Nov | Phase 4 happy-path orders |  |
| Wed 25 Nov | Finish Phase 4; start Phase 5 | **Gate 2: 5 out of 5 happy-path orders** |
| Thu 26 Nov | Hands-on session; Phase 5 approval round trip |  |
| Fri 27 Nov | Phase 5 exception scenarios | 10 out of 10 scenarios by hand |
| Sat 28 Nov | Phase 6 polish; Phase 7 Tamil and numbers |  |
| Sun 29 Nov | Phase 7 noise and real-user test; record eval audio; LinkedIn post 3 |  |
| Mon 30 Nov | Phase 8 harness |  |
| Tue 1 Dec | Phase 8 report and fixes; start Phase 9 deploy | **Gate 3: every metric measured** |
| Wed 2 Dec | Phase 9 Ops agent and Gemini Enterprise |  |
| Thu 3 Dec | Phase 9 end-to-end test; Phase 10 rehearsal (idea deadline today; already submitted) |  |
| Fri 4 Dec | Phase 10 recording takes |  |
| Sat 5 Dec | Phase 10 edit and submit; LinkedIn post 4 | **Gate 4: submitted** |
| Sun 6 Dec | Buffer; prototype deadline |  |

### Cut list (drop from the top first)

1. Bonus features: usual-item suggestions and end-of-day summaries
2. The ops dashboard charts (keep the event timeline)
3. The undo button
4. Tamil-English (keep Hinglish and Indian English, both on the language list)
5. Gemini Enterprise registration (fall back to the Agent Engine playground)

**Never cut:** interruption handling, a real backend action, at least one exception with manager approval, the latency badge, the action log, and measured numbers.

### Risk plan

| If this happens | Trigger | Do this |
| --- | --- | --- |
| ADK cannot drive `gemini-3.8-live` properly | Gate 1 missed on Sun 22 Nov | Switch the voice server to the Gen AI SDK's Live connection; keep the same tools as plain functions |
| Spoken corrections keep failing | Correction scenarios under 7 out of 10 | Make the read-back mandatory after every correction; test the Extended Thinking variant |
| Latency above 1.8 s p90 | Phase 3 baseline | Move Cloud Run to the model's region; shrink the prompt and tool results |
| Credits running low | Spend over $50 before 1 Dec | Cut eval runs to the 30 Hinglish orders; set min instances to 0 except while recording |
| Behind schedule | Any gate missed by more than a day | Apply the cut list, top first |

The PRD's risk table covers the product risks in more detail.

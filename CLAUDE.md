# CLAUDE.md — Aadesh AI

Read this first in every session. The full specs are in `docs/PRD.md` (what to build) and
`docs/BUILD_PLAN.md` (how, phase by phase, with code). Follow them; ask before changing scope.

## What we are building

**Aadesh AI** ("aadesh" = order/instruction in Hindi) is a real-time voice agent for FMCG
(Fast-Moving Consumer Goods) field sales reps. The rep speaks an order in Hinglish, Tamil-English
or English at a noisy shop counter. The agent finds the shop and products, checks stock, credit
and offers, reads the order back (the rep can interrupt and correct it), asks the area manager for
a one-tap approval if a rule is broken, places the order in a mock DMS (Distributor Management
System) and confirms by voice.

Hackathon: **Build with Google Gemini** (Hack2skill), **PS 02 — Voice-Driven Agentic Workflow
Automation**. The idea is **shortlisted**. Prototype + 1–2 min demo video due **6 Dec 2026**.

## Golden rules

1. **Gemini proposes, code decides.** Gemini 3.8 Live handles listening, speaking and choosing
   tools. Every business rule (stock, credit, overdue, discount, duplicates, anomalies, state
   changes) lives in plain Python in `dms/rules.py` / `dms/orders.py`. Never put a business rule
   only in the prompt.
2. The agent never says "order placed" until `place_order` returns `ok=true` with an order id.
   `place_order` refuses unless the read-back was confirmed and no approval is pending.
3. Keep tool results small (only what the agent must speak). They are re-billed every turn.
4. Never invent data in tools. Synthetic seed data only; no real customer data.
5. Use model `gemini-3.8-live` (older Live models are shut down). Text agent: `gemini-3.5-flash`.
   Vertex AI is now called **Gemini Enterprise Agent Platform**; the SDK flag is still
   `vertexai=True` / `GOOGLE_GENAI_USE_VERTEXAI=TRUE` unless the SDK says otherwise.
6. If ADK cannot drive a Gemini 3.8 Live feature, fall back to `google-genai`
   `client.aio.live.connect` and keep the same tool functions.
7. Small, working steps. Run the relevant tests after each change. Don't refactor unrelated code.

## Architecture (short)

```
Rep app (React PWA, mic 16 kHz PCM up / 24 kHz PCM down)
   │ WebSocket  wss://<voice>/ws/{rep_id}/{session_id}
Voice server (FastAPI + ADK bidi-streaming, Cloud Run)  ──Live API──►  Gemini 3.8 Live
   │ REST (11 agent tools)
Mock DMS API (FastAPI, Cloud Run): search, rules engine, orders, approvals, events
   │
Firestore (system of record + real-time feed) ──► Manager console, Ops dashboard (React)
Ops agent (ADK text, gemini-3.5-flash) on Agent Engine, registered in Gemini Enterprise → DMS
```

## Repo layout

```
dms/         mock distributor system (FastAPI): models, search, rules, orders, routes, tests
voice/       voice server (FastAPI + ADK): main (WebSocket bridge), agent, prompt, tools, watcher
ops_agent/   text ADK agent for Gemini Enterprise
web/         React app (/rep /manager /ops /demo) — created in Phase 6; worklets already here
data/        seed.py — synthetic catalogue, shops, reps, stock, schemes, order history
eval/        scenarios, audio, harness (run.py), mix_noise.py, report
scripts/     smoke_live.py (Phase 0 check)
docs/        PRD.md, BUILD_PLAN.md
```

## Commands

```bash
uv sync                                   # install Python deps
uv run python scripts/smoke_live.py       # Phase 0: Gemini 3.8 Live replies in Hindi
uv run python data/seed.py [--firestore]  # regenerate data/fixtures.json (+ load Firestore)
DMS_FIRESTORE=1 uv run uvicorn dms.main:app --port 8081   # drop the env var to skip Firestore
uv run uvicorn voice.main:app --port 8080
# No --reload: on Windows it hangs on open WebSockets and keeps serving OLD code. Restart by hand.
# A DMS restart drops in-memory orders (Firestore keeps the copies).
uv run python scripts/text_order.py "<shop>" "<item>" "bas" "haan sahi hai" ["@approve note"]  # typed e2e order
uv run python scripts/number_check.py     # 22 spoken Hindi/Tamil numbers -> DMS boxes (typed)
uv run python eval/noise_check.py [--snr 10|--clean|--tamil] [--ptt]   # 10 spoken orders in noise, line accuracy
uv run python scripts/voice_samples.py    # eval/voices/<voice>.wav to pick VOICE_NAME
# voice server knobs: VOICE_NAME (Kore, default when ?voice= is absent), VAD_START (LOW|HIGH), VAD_SILENCE_MS (600)
# rep app Settings tab: agent voice (samples in web/public/voices), noisy shop mode (hold-to-talk), noise suppression
uv run pytest -q
# bonus (FR-34): GET /api/summary?rep_id=|manager_id= -> voice/summary.py (gemini-3.5-flash) words DMS /reports/day
#   facts: tags rep_said lines, rep recap (own language, spoken), shop WhatsApp text, manager brief; flags unknown numbers
# deploy (one Cloud Run service, see Dockerfile): build, push, deploy
docker build -t asia-south1-docker.pkg.dev/aadesh-ai-515413/aadesh/app:vN . && docker push asia-south1-docker.pkg.dev/aadesh-ai-515413/aadesh/app:vN
gcloud run deploy aadesh --image asia-south1-docker.pkg.dev/aadesh-ai-515413/aadesh/app:vN --region asia-south1   # keeps env/SA/scaling
gcloud run services update aadesh --region asia-south1 --min-instances 0   # after recording, to save credits
gcloud emulators firestore start          # local Firestore for tests
```
Env vars: copy `.env.example` to `.env`.

## Phases and status (update the checkboxes as you go)

Today is ~21 Nov; the original plan started 17 Nov, so the schedule is compressed. Gates matter.

- [x] Phase 1 — Idea submitted and shortlisted
- [x] Phase 0 — Setup: GCP project aadesh-ai-515413, APIs, Firestore, budget (aadesh-ai-budget),
      region asia-south1, smoke test passes, web shell builds
- [x] Phase 2 — Mock DMS: seed data, search, rules engine, orders, approvals, tests
      (in-memory store from data/fixtures.json, mirrored to Firestore with DMS_FIRESTORE=1; p95 4 ms local)
- [ ] Phase 3 — Voice core: browser ↔ voice server ↔ Gemini 3.8 Live, barge-in, latency badge
      → **Gate 1: voice works on a phone** — MET 21 Nov (phone via cloudflared tunnel).
      Left: barge-in timing (~200 ms) not measured; baseline has 8 turns, p90 4.7 s (see README)
- [x] Phase 4 — Agent brain: 11 tools, prompt, happy-path orders → **Gate 2: 5/5 orders**
      (accepted 4/5 by voice on 21 Nov; 5th failed on ambiguous pack, fixed with ASK_REP_FIRST guard,
      re-tested by text only — verify by voice in Phase 5)
- [x] Phase 5 — Exceptions, approvals, confirmation guard, undo, 10 scenarios
      (10/10 typed through the real stack, scripts/exception_scenarios.sh; approval announced ~1.7 s after
      the manager decides. Not yet re-run by voice. Undo countdown UI is Phase 6.)
- [x] Phase 6 — Frontends: rep app, manager console, ops dashboard, /demo layout
      (23 Nov: full UI redesign, design tokens in web/src/index.css, shared kit in web/src/ui.tsx; rep app has
      Today / Orders / Inbox / Settings tabs. /demo 1080p and one-handed phone checks skipped by user)
- [x] Phase 7 — Tamil-English, Hindi numbers/units, noise hardening
      (22 Nov: Tamil aliases/units/yes-no; 22/22 number cases; Tamil-English audio order placed clean + 10 dB;
      10-order check 19/19 lines at 10 dB and 5 dB with synthetic babble; VAD start LOW, silence 600 ms;
      "noisy shop" hold-to-talk switch (?ptt=1) fixed missed short replies in noise.
      23 Nov, user decision: real noise recording, echo, NS on/off and 3-person test SKIPPED; voice is picked
      per rep in the rep app's Settings tab (default Kore, `?voice=` on the WebSocket). Log: eval/real_user_log.md)
- [ ] Phase 8 — Eval harness + metrics → **Gate 3: every metric measured**
- [ ] Phase 9 — Deploy (Cloud Run, Firebase Hosting) + Ops agent in Gemini Enterprise
      (24 Nov, user decision: ONE Cloud Run service `aadesh` in asia-south1 runs DMS (internal :8081) + voice +
      built web app (no Firebase Hosting; WebSockets can't go through it). min=max=1 instance (in-memory state).
      Live: https://aadesh-593498383665.asia-south1.run.app. Left: Ops agent, Agent Engine, Gemini Enterprise)
- [ ] Phase 10 — Demo video, submission, LinkedIn → **Gate 4: submitted by 5 Dec**

Cut list if behind (drop top first): bonus features → dashboard charts → undo → Tamil →
Gemini Enterprise registration. Never cut: interruption, real backend action, one exception
with manager approval, latency badge, action log, measured numbers.

## Conventions

- Python 3.12, FastAPI, Pydantic v2, async httpx, `ruff` for lint/format, `pytest`.
- TypeScript + React + Vite + Tailwind for `web/`.
- Money in rupees as integers (paise optional later); quantities stored in **boxes**.
- Spoken unit words: peti/carton/case = carton, dabba/box = box, packet/piece = unit,
  darjan = 12, aadha 0.5, sawa +0.25, dedh 1.5, paune −0.25, dhai 2.5.
- Every tool call logs an event (name, args summary, result summary, latency_ms) to Firestore.
- Secrets only via env / Secret Manager. Never commit `.env` or keys.

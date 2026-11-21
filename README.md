# Aadesh AI

Real-time voice agent that lets FMCG (Fast-Moving Consumer Goods) field sales reps book orders
by speaking Hinglish, Tamil-English or English. Built on Gemini 3.8 Live and ADK on Gemini
Enterprise Agent Platform for the **Build with Google Gemini** hackathon (PS 02).

- What to build: `docs/PRD.md`
- How to build it, phase by phase: `docs/BUILD_PLAN.md`
- Working notes for Claude Code: `CLAUDE.md`

## Region

`asia-south1` (Mumbai) for Gemini 3.8 Live, Cloud Run and Firestore. Smoke test passes there (21 Nov).

## Latency baseline (Phase 3, 21 Nov)

End of rep speech to first agent audio, client-measured, local voice server, Gemini in asia-south1.
8 turns over 2 sessions: p50 ≈ 0.79 s, p90 ≈ 4.7 s (sorted ms: 336, 354, 379, 456, 1116, 1214, 3883, 4672).
Two outliers (3.9 s, 4.7 s) not yet explained: suspect turns where the agent tried a DMS tool (DMS not running)
or the 300 ms silence gate firing on a mid-sentence pause. Re-measure with the DMS up in Phase 4.

## Quick start

```bash
cp .env.example .env          # fill in your project
uv sync
uv run python scripts/smoke_live.py
uv run uvicorn dms.main:app --reload --port 8081
uv run pytest -q
cd web && pnpm install && pnpm dev
```

## Project & Region Configuration
- **Project Name:** Aadesh-AI
- **GCP Project ID (GOOGLE_CLOUD_PROJECT):** `aadesh-ai-515413`
- **Region (REGION / GOOGLE_CLOUD_LOCATION):** `asia-south1`
- **Live Model:** `gemini-3.8-live`

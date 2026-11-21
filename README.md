# Aadesh AI

Real-time voice agent that lets FMCG (Fast-Moving Consumer Goods) field sales reps book orders
by speaking Hinglish, Tamil-English or English. Built on Gemini 3.8 Live and ADK on Gemini
Enterprise Agent Platform for the **Build with Google Gemini** hackathon (PS 02).

- What to build: `docs/PRD.md`
- How to build it, phase by phase: `docs/BUILD_PLAN.md`
- Working notes for Claude Code: `CLAUDE.md`

## Quick start

```bash
cp .env.example .env          # fill in your project
uv sync
uv run python scripts/smoke_live.py
uv run uvicorn dms.main:app --reload --port 8081
uv run pytest -q
```

REGION = 'asia-south1'
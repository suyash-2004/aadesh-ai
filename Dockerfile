# One Cloud Run service: DMS (internal :8081) + voice server (public $PORT) + built web app.
FROM node:22-slim AS web
WORKDIR /web
RUN corepack enable && corepack prepare pnpm@9.15.9 --activate  # matches the lockfile; pnpm 11 fails on ignored builds
COPY web/package.json web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY dms/ dms/
COPY voice/ voice/
COPY data/fixtures.json data/fixtures.json
COPY --from=web /web/dist web/dist
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 DMS_URL=http://127.0.0.1:8081
# ponytail: two processes in one container; if the DMS dies the voice server keeps running without it
CMD uvicorn dms.main:app --host 127.0.0.1 --port 8081 & exec uvicorn voice.main:app --host 0.0.0.0 --port ${PORT:-8080}

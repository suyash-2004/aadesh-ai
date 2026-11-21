"""Mock DMS API. Endpoints are listed in docs/PRD.md → Mock DMS REST API. Build them in Phase 2."""
from fastapi import FastAPI

app = FastAPI(title="Aadesh AI — mock DMS")


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "service": "dms"}


# TODO(Phase 2): routes for /retailers/search, /retailers/{id}, /products/search, /inventory/{sku},
# /orders (create, read, lines, evaluate, confirm, place, cancel), /approvals (create, list, decide),
# /metrics/summary, /events — backed by Firestore via repo.py, rules from rules.py.

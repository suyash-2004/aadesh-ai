"""In-memory store loaded from data/fixtures.json, with write-through to Firestore for the live screens.

ponytail: state lives in one process (single Cloud Run instance). A restart loses live orders; reload them
from Firestore at startup if that ever matters. Firestore writes are fire-and-forget so tools stay fast.
"""
import asyncio
import json
import logging
import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import search
from .models import Approval, Order, OrderLine, Product, Retailer, Stock

log = logging.getLogger("dms")
FIXTURES = Path(__file__).parent.parent / "data" / "fixtures.json"


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:6].upper()}"


class Store:
    def __init__(self, data: dict, firestore: bool = False):
        self.products = {p["sku"]: Product(**p) for p in data["products"]}
        self.product_index = [search.prepare(p) for p in data["products"]]
        self.retailers = {r["retailer_id"]: Retailer(**r) for r in data["retailers"]}
        self.retailer_index = [search.prepare(r) for r in data["retailers"]]
        self.stock = {s["sku"]: Stock(**s) for s in data["inventory"]}
        self.schemes: list[dict] = data["schemes"]
        self.reps = {r["rep_id"]: r for r in data["reps"]}
        self.managers = {m["manager_id"]: m for m in data["managers"]}
        self.orders: dict[str, Order] = {}
        self.approvals: dict[str, Approval] = {}
        self.events: list[dict] = []
        now = datetime.now(UTC)
        for o in data.get("orders", []):
            o = dict(o)
            placed = now - timedelta(hours=o.pop("placed_hours_ago", 0))
            lines = [OrderLine(sku=line["sku"], boxes=line["boxes"], unit_price=self.products[line["sku"]].ptr,
                               line_total=line["boxes"] * self.products[line["sku"]].ptr) for line in o.pop("lines")]
            order = Order(**o, lines=lines, placed_at=placed, readback_confirmed=True)
            order.total = order.subtotal = sum(line.line_total for line in lines)
            self.orders[order.order_id] = order
        self._db = None
        if firestore:
            from google.cloud.firestore import AsyncClient
            self._db = AsyncClient()
        self._dirty: dict[tuple[str, str], dict] = {}  # latest version of each doc waiting to be written
        self._writer: asyncio.Task | None = None

    @classmethod
    def load(cls, path: Path = FIXTURES) -> "Store":
        return cls(json.loads(path.read_text(encoding="utf-8")), firestore=os.getenv("DMS_FIRESTORE") == "1")

    def save(self, collection: str, doc_id: str, doc: dict) -> None:
        """Mirror a document to Firestore in the background (no-op in tests / without DMS_FIRESTORE=1)."""
        if not self._db:
            return
        # one sequential writer: parallel set() calls on the same doc can land out of order (stale DRAFT wins)
        self._dirty.pop((collection, doc_id), None)
        self._dirty[(collection, doc_id)] = doc
        if self._writer is None or self._writer.done():
            try:
                self._writer = asyncio.get_running_loop().create_task(self._flush())
            except RuntimeError:
                pass

    async def _flush(self) -> None:
        while self._dirty:
            (coll, doc_id), doc = self._dirty.popitem()  # ponytail: newest first; order across docs doesn't matter
            try:
                await self._db.collection(coll).document(doc_id).set(doc)
            except Exception as e:  # keep serving; the screens just miss this update
                log.error("firestore write %s/%s failed: %s", coll, doc_id, e)

    def save_order(self, order: Order) -> None:
        self.save("orders", order.order_id, order.model_dump(mode="json"))

    def save_approval(self, a: Approval) -> None:
        self.save("approvals", a.approval_id, a.model_dump(mode="json"))

    def log(self, kind: str, name: str, **fields) -> dict:
        """Action-log event (PRD: events collection). fields: session_id, order_id, args_summary, ..."""
        ev = {"event_id": new_id("E"), "kind": kind, "name": name, "ts": datetime.now(UTC).isoformat(), **fields}
        self.events.append(ev)
        self.save("events", ev["event_id"], ev)
        return ev

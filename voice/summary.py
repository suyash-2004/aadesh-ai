"""End-of-day summary (PRD FR-34, PS 02 bonus): classify what the rep said, then write the day for three
audiences: the rep (spoken, own language), the manager (English brief), the shop owner (WhatsApp message).

Gemini proposes the wording; code decides the numbers. Facts come from the DMS (dms/orders.py day_report),
totals shown on screen come from those facts, and numbers_ok() flags any figure Gemini wrote that the facts
do not contain.
"""
import hashlib
import json
import os
import re
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel

LABELS = ("order_item", "correction", "confirmation", "complaint", "stock_request", "competitor_info",
          "payment", "other")
LANG = {"hi": "Hinglish (Hindi in Latin script mixed with English, as Delhi sales reps talk)",
        "ta": "Tanglish (Tamil in Latin script mixed with English, as Chennai sales reps talk)", "en": "English"}


class Tag(BaseModel):
    i: int
    label: Literal[LABELS]


class ShopMsg(BaseModel):
    order_id: str
    message: str


class Out(BaseModel):
    tags: list[Tag]
    rep_recap: str
    manager_brief: list[str]
    shop_messages: list[ShopMsg]


PROMPT = """You turn one field sales day into content for different readers. The JSON below holds every fact;
use only those facts and never add an order, item, quantity, amount or date that is not there.

1. tags: label every rep_said entry by its index i with what the rep was doing: order_item (naming items or
   quantities), correction (changing something already said), confirmation (yes/no to a read-back), complaint
   (shop or product problem), stock_request (asking for stock or a product we lack), competitor_info (other
   brands, their prices or schemes), payment (money, credit, dues), other.
2. rep_recap (only if "rep" is in want): 3 to 5 short sentences to be read aloud to the rep, in {rep_lang}.
   Orders placed and value, what is waiting or was rejected, and one useful follow-up drawn from the complaints,
   stock requests or competitor info, if any. Plain words, no markdown, rupee amounts written as numbers.
3. manager_brief (only if "manager" is in want): 3 to 6 English bullet strings for the area manager: totals,
   approvals given or pending, exceptions, and market signals from the tagged rep_said (complaints, stock
   requests, competitor info), naming the rep and shop.
4. shop_messages (only if "shop" is in want): one WhatsApp message per PLACED order, to the shop owner by name,
   in {shop_lang}: items with quantities, free goods and offers, total in rupees, delivery date. Warm, short,
   signed by the rep's first name.
Leave any output not in want empty.

want: {want}
facts:
{facts}"""

_client: genai.Client | None = None  # made on first use: GOOGLE_GENAI_USE_VERTEXAI etc. come from .env
_cache: dict[str, dict] = {}  # ponytail: in-process, keyed by facts; same day + no new events = no new bill


def numbers_ok(texts: list[str], facts: dict) -> list[int]:
    """Numbers Gemini wrote that appear nowhere in the facts (small counts up to 12 always pass)."""
    known = {int(n) for n in re.findall(r"\d+", json.dumps(facts, ensure_ascii=False))}
    said = {int(n.replace(",", "")) for t in texts for n in re.findall(r"\d[\d,]*", t)}
    return sorted(n for n in said if n > 12 and n not in known)


async def summarise(facts: dict, want: list[str]) -> dict:
    key = hashlib.sha1(json.dumps([facts, want], sort_keys=True).encode()).hexdigest()
    if key in _cache:
        return _cache[key]
    lang = facts["reps"][0]["language"] if len(facts["reps"]) == 1 else "en"
    prompt = PROMPT.format(rep_lang=LANG[lang], shop_lang=LANG[lang], want=want,
                           facts=json.dumps(facts, ensure_ascii=False))
    global _client
    _client = _client or genai.Client()
    r = await _client.aio.models.generate_content(
        model=os.getenv("TEXT_MODEL", "gemini-3.5-flash"), contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=Out,
                                           temperature=0.3))
    out = Out.model_validate_json(r.text)
    said = {s["i"]: s for s in facts["rep_said"]}
    tagged = [{**said[t.i], "label": t.label} for t in out.tags if t.i in said]
    placed = {o["order_id"] for o in facts["orders"] if o["status"] == "PLACED"}
    shop = [m.model_dump() for m in out.shop_messages if m.order_id in placed]  # no messages for unplaced orders
    texts = [out.rep_recap, *out.manager_brief, *(m["message"] for m in shop)]
    res = {"date": facts["date"], "language": lang, "totals": facts["totals"], "said": tagged,
           "labels": {lb: sum(t["label"] == lb for t in tagged) for lb in LABELS if any(t["label"] == lb for t in tagged)},
           "rep_recap": out.rep_recap, "manager_brief": out.manager_brief,
           "shop_messages": [{**m, **{k: o[k] for o in facts["orders"] if o["order_id"] == m["order_id"]
                                      for k in ("shop", "owner", "total")}} for m in shop],
           "unverified_numbers": numbers_ok(texts, facts)}
    _cache[key] = res
    return res


if __name__ == "__main__":  # self-check, no Gemini call
    f = {"totals": {"value_placed": 4410}, "orders": [{"lines": [{"qty": "4 box (1 carton)"}]}]}
    assert numbers_ok(["Total ₹4,410, 4 box, 2 orders"], f) == []
    assert numbers_ok(["Total ₹4,500"], f) == [4500]
    print("ok")

"""Fuzzy, sound-alike and cross-script product/shop search. See docs/BUILD_PLAN.md → Phase 2, step 3."""
import re

import jellyfish
from indic_transliteration import sanscript
from rapidfuzz import fuzz

from .config import RULES

FILLER = {"wala", "vala", "waala", "ka", "ki", "ke", "packet", "dabba", "ji", "dukaan", "dukan"}
PACK = re.compile(r"(\d+(?:\.\d+)?)\s*(g|gm|gram|grams|kg|ml|l|ltr|litre)\b")


def normalise(q: str) -> str:
    q = q.strip().lower()
    if re.search(r"[ऀ-ॿ]", q):  # Devanagari
        q = sanscript.transliterate(q, sanscript.DEVANAGARI, sanscript.ITRANS).lower()
    if re.search(r"[஀-௿]", q):  # Tamil
        q = sanscript.transliterate(q, sanscript.TAMIL, sanscript.ITRANS).lower()
    q = re.sub(r"[^\w\s.]", " ", q)
    return " ".join(w for w in q.split() if w not in FILLER)


def pack_key(text: str) -> str | None:
    m = PACK.search(text.lower())
    if not m:
        return None
    unit = {"gm": "g", "gram": "g", "grams": "g", "ltr": "l", "litre": "l"}.get(m.group(2), m.group(2))
    return f"{m.group(1)}{unit}"


def score(query: str, aliases: list[str], pack: str | None = None) -> float:
    q = normalise(query)
    if not q:
        return 0.0
    names = [normalise(a) for a in aliases]
    best = max((fuzz.WRatio(q, a) for a in names), default=0.0)
    first = q.split()[0]
    if any(jellyfish.metaphone(first) == jellyfish.metaphone(a.split()[0]) for a in names if a):
        best += 8  # sounds alike
    want = pack_key(query)
    if want and pack:
        best += 10 if want == pack.replace(" ", "").lower() else -15
    return float(best)


def rank(query: str, items: list[dict], alias_key: str = "aliases", limit: int = 5) -> dict:
    """items: dicts with `aliases` (and optional `pack_size`). Returns {matches, ambiguous}."""
    scored = sorted(
        ((score(query, it[alias_key] + [it.get("name", "")], it.get("pack_size")), it) for it in items),
        key=lambda x: x[0],
        reverse=True,
    )
    matches = [{"score": round(s, 1), **it} for s, it in scored[:limit] if s >= RULES.match_min_score]
    ambiguous = len(matches) >= 2 and (
        matches[0]["score"] - matches[1]["score"] < RULES.match_ambiguous_gap
        or matches[0]["score"] < RULES.match_confident_score
    )
    return {"matches": matches, "ambiguous": ambiguous}

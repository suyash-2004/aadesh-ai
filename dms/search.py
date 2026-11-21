"""Fuzzy, sound-alike and cross-script product/shop search. See docs/BUILD_PLAN.md → Phase 2, step 3."""
import re

import jellyfish
from indic_transliteration import sanscript
from rapidfuzz import fuzz

from .config import RULES

FILLER = {"wala", "vala", "waala", "ka", "ki", "ke", "packet", "dabba", "ji", "dukaan", "dukan", "kadai", "the"}
PACK = re.compile(r"(\d+(?:\.\d+)?)\s*(g|gm|gram|grams|kg|kilo|ml|l|ltr|litre|liter|ग्राम|किलो|लीटर|मिली)(?!\w)")
UNIT = {"gm": "g", "gram": "g", "grams": "g", "kilo": "kg", "ltr": "l", "litre": "l", "liter": "l",
        "ग्राम": "g", "किलो": "kg", "लीटर": "l", "मिली": "ml"}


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
    return f"{m.group(1)}{UNIT.get(m.group(2), m.group(2))}" if m else None


def prepare(item: dict, alias_key: str = "aliases") -> dict:
    """Precompute normalised names once at load; search then only normalises the query."""
    extra = [f"{item['name']} {item['area']}"] if "area" in item else []  # shops: "Murugan Stores T Nagar"
    names = [n for n in (normalise(a) for a in item[alias_key] + [item["name"]] + extra) if n]
    return {"item": item, "names": names, "sounds": {jellyfish.metaphone(n.split()[0]) for n in names},
            "pack": item.get("pack_size", "").replace(" ", "").lower() or None}


def score(query: str, prepared: dict) -> float:
    q = normalise(PACK.sub(" ", query.lower()))
    if not q:
        return 0.0
    # WRatio alone scores any substring ~100 ("murugan stores" vs "murugan departmental store");
    # blending token_set_ratio rewards names whose words match fully, so the exact name wins
    best = max((0.5 * fuzz.WRatio(q, n) + 0.5 * fuzz.token_set_ratio(q, n) for n in prepared["names"]), default=0.0)
    words = set(q.split())
    if any(len(n.split()) > 1 and set(n.split()) <= words for n in prepared["names"]):
        best += 10  # the query says a known multi-word name in full (a bare owner name stays ambiguous)
    if jellyfish.metaphone(q.split()[0]) in prepared["sounds"]:
        best += 8  # sounds alike
    want = pack_key(query)
    if want and prepared["pack"] and best >= RULES.match_min_score:  # pack can't rescue a wrong name
        best += 10 if want == prepared["pack"] else -15
    return float(best)


def rank(query: str, prepared: list[dict], limit: int = 5) -> dict:
    """Returns {matches: [(score, item)], ambiguous}. ambiguous = top two close, or best not confident."""
    scored = sorted(((score(query, p), p["item"]) for p in prepared), key=lambda x: x[0], reverse=True)
    matches = [(round(s, 1), it) for s, it in scored[:limit] if s >= RULES.match_min_score]
    ambiguous = bool(matches) and (
        matches[0][0] < RULES.match_confident_score
        or (len(matches) >= 2 and matches[0][0] - matches[1][0] < RULES.match_ambiguous_gap)
    )
    return {"matches": matches, "ambiguous": ambiguous}

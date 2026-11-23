"""20 tricky spoken queries (Phase 2 Done-when). top = expected best SKU (None = must not match)."""
import pytest

from dms import search
from dms.repo import Store

S = Store.load()

CASES = [
    ("maggi 70 gram", "MAGGI-70G", False),
    ("megi 280 gram", "MAGGI-280G", False),
    ("maggi", "MAGGI-*", True),  # pack missing -> agent must ask
    ("maggi chhota wala", "MAGGI-*", True),
    ("पारले जी 70 ग्राम", "PARLEG-70G", False),
    ("parle ji 250 gram", "PARLEG-250G", False),
    ("surf 1 kg", "SURFEXCEL-1KG", False),
    ("सर्फ एक्सेल 500 gram", "SURFEXCEL-500G", False),
    ("aerial 1 kg", "ARIEL-1KG", False),
    ("thumbs up 2 litre", "THUMSUP-2L", False),
    ("kolgate 200 gram", "COLGATE-200G", False),
    ("red lable 500 gram", "REDLABEL-500G", False),
    ("tata namak", "TATASALT-1KG", False),
    ("மேகி 70g", "MAGGI-70G", False),
    ("கோல்கேட் 100g", "COLGATE-100G", False),
    ("lifeboy 100 gram", "LIFEBUOY-100G", False),
    ("kurkuri 90 gram", "KURKURE-90G", False),
    ("fruity 600 ml", "FROOTI-600ML", False),
    ("good day 200 gram", "GOODDAY-200G", False),
    # Tamil-English (Phase 7)
    ("பார்லே ஜி 70g", "PARLEG-70G", False),
    ("சர்ஃப் எக்செல் 1kg", "SURFEXCEL-1KG", False),
    ("லிம்கா 750ml", "LIMCA-750ML", False),
    ("manjal thool 200 gram", "CATCHHALDI-200G", False),
    ("kadugu ennai 1 litre", "DHARA-1L", False),
    ("ஹல்திராம் 200g", "HALDIRAM-200G", False),
    ("xyz qwerty", None, None),
    ("bournvita 500 gram", None, None),  # not in catalogue; the pack size alone must not match Vim 500g
]


@pytest.mark.parametrize("query,top,ambiguous", CASES)
def test_product_search(query, top, ambiguous):
    res = search.rank(query, S.product_index)
    if top is None:
        assert not res["matches"], res["matches"][:1]
        return
    best = res["matches"][0][1]["sku"]
    assert best == top if not top.endswith("*") else best.startswith(top[:-1]), (query, res["matches"][:3])
    if ambiguous is not None:
        assert res["ambiguous"] == ambiguous


def test_shop_search():
    assert search.rank("murugan stores", S.retailer_index)["matches"][0][1]["retailer_id"] == "R-041"
    assert search.rank("sharma general store", S.retailer_index)["matches"][0][1]["retailer_id"] == "R-003"
    ids = [m[1]["retailer_id"] for m in search.rank("gupta kirana", S.retailer_index)["matches"]]
    assert ids[0] == "R-014"
    res = search.rank("Murugan Stores T Nagar", S.retailer_index)  # exact name beats "Murugan Departmental Store"
    assert res["matches"][0][1]["retailer_id"] == "R-041" and not res["ambiguous"]
    assert search.rank("gupta ji ki dukaan", S.retailer_index)["ambiguous"]  # 3 Gupta shops: agent must ask


def test_search_does_not_call_low_stock_short(monkeypatch):
    # 4 boxes left is enough for a 4-box order; only set_line knows the asked quantity (bug seen 23 Nov)
    from dms import main
    monkeypatch.setattr(main.svc, "free_stock", lambda s, sku: 4)
    view = main.product_view(main.store.products["SURFEXCEL-4KG"])
    assert view["stock"] == "ok" and view["available"] == 4 and "substitutes" not in view

"""Rules, state changes and order flows against the seeded store (no Firestore)."""
from datetime import UTC, datetime, timedelta

import pytest

from dms import orders as svc
from dms.models import Order, OrderStatus as S, TRANSITIONS
from dms.repo import Store
from dms.rules import discount_rule, duplicate_rule


def draft(shop="R-041", rep="rep4"):
    s = Store.load()
    return s, svc.create_order(s, shop, rep, "t1")


# ---------- every legal and illegal transition ----------

@pytest.mark.parametrize("src", list(S))
@pytest.mark.parametrize("dst", list(S))
def test_transitions(src, dst):
    o = Order(order_id="O", retailer_id="R", rep_id="r", session_id="s", status=src)
    if dst in TRANSITIONS[src]:
        svc.transition(o, dst)
        assert o.status == dst
    else:
        with pytest.raises(svc.IllegalTransition):
            svc.transition(o, dst)


# ---------- rules ----------

def test_discount_and_duplicate_rules():
    o = Order(order_id="O", retailer_id="R", rep_id="r", session_id="s", extra_discount_pct=3)
    assert discount_rule(o).code == "DISCOUNT"
    s = Store.load()
    seed = s.orders["O-SEED01"]
    o.lines = seed.lines[:3]
    assert duplicate_rule(o, [seed]).code == "DUPLICATE"
    o.lines = seed.lines[:1] + [seed.lines[0].model_copy(update={"sku": "VIM-155G"})]
    assert duplicate_rule(o, [seed]) is None  # 50% overlap < 70%


def test_duplicate_flagged_for_seeded_morning_order():
    s, o = draft("R-022", "rep2")
    for sku, n in [("PARLEG-70G", 10), ("MAGGI-70G", 2), ("LUX-100G", 6)]:
        svc.set_line(s, o, sku, n, "box")
    assert "DUPLICATE" in [i["code"] for i in svc.evaluate(s, o)["issues"]]


def test_yes_guard():
    for yes in ["haan sahi hai", "haan ji kar do", "yes confirm", "aama seri", "theek hai", "aamam podunga", "சரி", "ஆமாம் போடுங்க"]:
        assert svc.is_clear_yes(yes), yes
    for no in ["nahi ruko", "chahiye kya?", "haan nahi, 8 carton", "wait", "illa", "vendam", "இல்லை", "aama, irunga"]:
        assert not svc.is_clear_yes(no), no


# ---------- lines, units, pricing ----------

def test_units_convert_to_boxes_and_schemes_apply():
    s, o = draft()
    r = svc.set_line(s, o, "MAGGI-70G", 5, "peti")  # 5 cartons x 12 boxes
    assert r["ok"] and r["line"]["boxes"] == 60 and r["line"]["free_boxes"] == 2
    r = svc.set_line(s, o, "PARLEG-70G", 24, "packet")  # 24 pieces = 2 boxes
    assert r["line"]["boxes"] == 2
    assert svc.set_line(s, o, "PARLEG-70G", 5, "packet")["reason"] == "NOT_WHOLE_BOXES"
    assert svc.set_line(s, o, "MAGGI-70G", 2, "பெட்டி")["line"]["boxes"] == 2  # Tamil box
    assert svc.set_line(s, o, "MAGGI-70G", 1, "அட்டைப்பெட்டி")["line"]["boxes"] == 12  # Tamil carton
    svc.set_line(s, o, "MAGGI-70G", 8, "carton")  # correction replaces the line
    assert [x.boxes for x in o.lines if x.sku == "MAGGI-70G"] == [96]


def test_display_keeps_spoken_unit_for_every_product():
    """Bug from a voice test: '4 box Surf Excel 4kg' (4 boxes/carton) showed as '1 carton'.
    Every product x unit: card, read-back and approval sheet show what the rep said; boxes stay canonical."""
    s, o = draft()
    for p in s.products.values():
        bpc, upb, multi = p.boxes_per_carton, p.units_per_box, p.boxes_per_carton > 1
        cases = [  # (qty, unit, boxes, expected text) - spoken unit first, biggest whole bigger unit in brackets
            (1, "box", 1, "1 box"),  # not a whole carton (or carton == box): no bracket
            (bpc, "box", bpc, f"{bpc} box (1 carton)" if multi else f"{bpc} box"),
            (2, "carton", 2 * bpc, "2 carton"),
            (upb, "piece", 1, f"{upb} piece (1 box)"),
            (upb * bpc, "piece", bpc, f"{upb * bpc} piece (1 carton)" if multi else f"{upb} piece (1 box)"),
        ]
        for qty, unit, boxes, want in cases:
            r = svc.set_line(s, o, p.sku, qty, unit)
            assert r["ok"], (p.sku, unit, r)
            assert r["line"]["boxes"] == boxes and r["line"]["qty"] == want, (p.sku, r["line"], want)
            summary = {x["sku"]: x["qty"] for x in svc.evaluate(s, o)["lines"]}
            assert summary[p.sku] == want, (p.sku, summary[p.sku], want)


def test_stock_out_offers_substitute():
    s, o = draft()
    r = svc.set_line(s, o, "SURFEXCEL-1KG", 2, "box")
    assert r["stock"] == "out" and r["substitutes"][0]["sku"] == "ARIEL-1KG"


# ---------- confirmation, placing, undo, approvals ----------

def test_place_refuses_without_confirmation():
    s, o = draft()
    svc.set_line(s, o, "PARLEG-70G", 10, "box")
    assert svc.place(s, o)["ok"] is False
    assert svc.confirm(s, o, "ruko ek minute")["reason"] == "NOT_A_CLEAR_YES"
    assert svc.place(s, o)["ok"] is False
    assert o.status == S.DRAFT


def test_happy_path_place_and_undo():
    s, o = draft()
    svc.set_line(s, o, "PARLEG-70G", 10, "box")
    before = s.stock["PARLEG-70G"].available
    assert svc.confirm(s, o, "haan sahi hai")["status"] == "READY"
    r = svc.place(s, o)
    assert r["ok"] and r["delivery_date"] and o.status == S.PLACED
    assert s.stock["PARLEG-70G"].available == before - 11  # 10 + 1 free
    assert svc.cancel(s, o, "haan cancel kar do")["ok"] and s.stock["PARLEG-70G"].available == before


def test_undo_window_closes():
    s, o = draft()
    svc.set_line(s, o, "PARLEG-70G", 10, "box")
    svc.confirm(s, o, "haan")
    svc.place(s, o)
    o.cancel_until = datetime.now(UTC) - timedelta(seconds=1)
    assert svc.cancel(s, o, "haan")["reason"] == "UNDO_WINDOW_OVER"


def test_confirm_blocked_while_stock_short():
    s, o = draft()
    svc.set_line(s, o, "SURFEXCEL-1KG", 2, "box")
    assert svc.confirm(s, o, "haan")["reason"] == "FIX_ISSUES_FIRST"


def test_credit_limit_approval_then_auto_place():
    s, o = draft("R-014", "rep2")  # outstanding 42,000 of 50,000
    svc.set_line(s, o, "MAGGI-70G", 8, "carton")
    r = svc.confirm(s, o, "haan sahi hai")
    assert r["status"] == "PENDING_APPROVAL" and r["approvals"][0]["type"] == "CREDIT_LIMIT"
    assert svc.place(s, o)["reason"] == "WAITING_FOR_APPROVAL"
    d = svc.decide(s, r["approvals"][0]["approval_id"], "APPROVE", "ok, collect next week", "mgr1")
    assert d["order_status"] == "PLACED" and o.delivery_date  # placed by the DMS itself


def test_overdue_rejection_returns_to_draft():
    s, o = draft("R-003", "rep1")  # 52 days overdue
    svc.set_line(s, o, "PARLEG-70G", 2, "box")
    r = svc.confirm(s, o, "haan")
    assert r["approvals"][0]["type"] == "OVERDUE"
    svc.decide(s, r["approvals"][0]["approval_id"], "REJECT", "collect payment first", "mgr1")
    assert o.status == S.DRAFT and not o.readback_confirmed

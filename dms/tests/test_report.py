"""End-of-day report: totals come from code, only today's real orders and this rep's words count."""
from dms import orders as svc
from dms.repo import Store


def test_day_report_totals():
    s = Store.load()
    o = svc.create_order(s, "R-041", "rep4", "t1")
    svc.set_line(s, o, s.retailers["R-041"].usual_items[0]["sku"], 2, "box")
    svc.evaluate(s, o)
    svc.confirm(s, o, "aama sari")
    assert svc.place(s, o)["ok"], o.issues
    s.log("transcript", "rep_said", rep_id="rep4", args_summary="Surf ka rate competitor se zyada hai")
    s.log("transcript", "rep_said", rep_id="rep1", args_summary="not mine")
    r = svc.day_report(s, ["rep4"])
    assert r["totals"]["orders_placed"] == 1 and r["totals"]["value_placed"] == o.total
    assert [x["order_id"] for x in r["orders"]] == [o.order_id]  # seed history excluded
    assert [x["text"] for x in r["rep_said"]] == ["Surf ka rate competitor se zyada hai"]

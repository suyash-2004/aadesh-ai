from dms.models import Order, Retailer, Stock
from dms.rules import anomaly_rule, credit_rule, overdue_rule, stock_rule
from dms.search import normalise, pack_key


def _retailer(**kw):
    base = dict(retailer_id="R1", name="Gupta Kirana", owner_name="Gupta", area="Sector 12", beat_id="B1",
                credit_limit=50000, outstanding=42000)
    return Retailer(**{**base, **kw})


def test_credit_limit_needs_approval():
    order = Order(order_id="O1", retailer_id="R1", rep_id="rep1", session_id="s1", total=18400)
    issue = credit_rule(order, _retailer())
    assert issue and issue.code == "CREDIT_LIMIT" and issue.data["over_by"] == 10400


def test_stock_short_and_out():
    assert stock_rule("MAGGI", 8, Stock(sku="MAGGI", available=6)).code == "STOCK_SHORT"
    assert stock_rule("SURF", 2, Stock(sku="SURF", available=0)).code == "STOCK_OUT"
    assert stock_rule("PARLE", 5, Stock(sku="PARLE", available=50)) is None


def test_overdue_and_anomaly():
    assert overdue_rule(_retailer(oldest_overdue_days=52)).code == "OVERDUE"
    assert anomaly_rule("PARLE", 500, 10, usual_boxes=10).code == "ANOMALY"
    assert anomaly_rule("PARLE", 12, 10, usual_boxes=10) is None


def test_normalise_and_pack():
    assert normalise("Maggi chhota wala") == "maggi chhota"
    assert pack_key("surf 1 kg") == "1kg"

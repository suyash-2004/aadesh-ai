"""Rules engine: pure functions, no I/O. Gemini never overrides these. See docs/PRD.md → Exception handling."""
from .config import RULES
from .models import Issue, Order, Retailer, Stock


def stock_rule(sku: str, boxes: int, stock: Stock) -> Issue | None:
    free = stock.available - stock.reserved
    if free >= boxes:
        return None
    return Issue(code="STOCK_SHORT" if free > 0 else "STOCK_OUT", severity="CONFIRM",
                 data={"sku": sku, "requested": boxes, "available": max(free, 0)})


def credit_rule(order: Order, retailer: Retailer) -> Issue | None:
    exposure = retailer.outstanding + order.total
    if exposure > retailer.credit_limit:
        return Issue(code="CREDIT_LIMIT", severity="APPROVAL",
                     data={"over_by": exposure - retailer.credit_limit, "limit": retailer.credit_limit,
                           "outstanding": retailer.outstanding, "order_total": order.total})
    return None


def overdue_rule(retailer: Retailer) -> Issue | None:
    if retailer.oldest_overdue_days > RULES.overdue_days:
        return Issue(code="OVERDUE", severity="APPROVAL", data={"days": retailer.oldest_overdue_days})
    return None


def discount_rule(order: Order) -> Issue | None:
    if order.extra_discount_pct > RULES.max_extra_discount_pct:
        return Issue(code="DISCOUNT", severity="APPROVAL",
                     data={"asked_pct": order.extra_discount_pct, "max_pct": RULES.max_extra_discount_pct})
    return None


def anomaly_rule(sku: str, boxes: int, boxes_per_carton: int, usual_boxes: float | None) -> Issue | None:
    too_many_cartons = boxes / max(boxes_per_carton, 1) > RULES.anomaly_max_cartons
    too_many_vs_usual = usual_boxes is not None and usual_boxes > 0 and boxes > RULES.anomaly_multiplier * usual_boxes
    if too_many_cartons or too_many_vs_usual:
        return Issue(code="ANOMALY", severity="CONFIRM", data={"sku": sku, "boxes": boxes, "usual": usual_boxes})
    return None


def order_level_issues(order: Order, retailer: Retailer) -> list[Issue]:
    """Checks run at read-back / confirmation time. Line-level checks run in orders.set_line()."""
    return [i for i in (credit_rule(order, retailer), overdue_rule(retailer), discount_rule(order)) if i]
    # TODO(Phase 5): duplicate_rule against recent orders of the same retailer

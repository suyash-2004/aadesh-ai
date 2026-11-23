"""Pydantic models for the mock DMS (Distributor Management System). See docs/PRD.md → Data model."""
from datetime import UTC, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class OrderStatus(str, Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    PLACED = "PLACED"
    CANCELLED = "CANCELLED"
    ABANDONED = "ABANDONED"


# legal state changes; everything else is rejected by orders.transition()
TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.DRAFT: {OrderStatus.READY, OrderStatus.ABANDONED},
    OrderStatus.READY: {OrderStatus.PLACED, OrderStatus.PENDING_APPROVAL},
    OrderStatus.PENDING_APPROVAL: {OrderStatus.PLACED, OrderStatus.DRAFT, OrderStatus.ABANDONED},
    OrderStatus.PLACED: {OrderStatus.CANCELLED},
    OrderStatus.CANCELLED: set(),
    OrderStatus.ABANDONED: set(),
}


class Product(BaseModel):
    sku: str
    brand: str
    name: str
    variant: str = ""
    pack_size: str
    units_per_box: int
    boxes_per_carton: int
    mrp: int
    ptr: int  # price to retailer, per box
    category: str
    aliases: list[str] = []
    substitute_skus: list[str] = []


class Retailer(BaseModel):
    retailer_id: str
    name: str
    owner_name: str
    aliases: list[str] = []
    area: str
    beat_id: str
    credit_limit: int
    outstanding: int
    oldest_overdue_days: int = 0
    status: Literal["active", "blocked"] = "active"
    usual_items: list[dict] = []  # [{sku, avg_boxes}]


class Stock(BaseModel):
    sku: str
    available: int  # boxes
    reserved: int = 0


class OrderLine(BaseModel):
    sku: str
    boxes: int  # canonical: stock, pricing and schemes all use boxes
    qty: float | None = None  # as the rep said it, for every display ("4 box" stays "4 box")
    unit: str | None = None  # carton | box | piece
    unit_price: int
    scheme_benefit: int = 0  # rupees off from percent schemes
    free_boxes: int = 0  # from free-goods schemes
    offer: str | None = None
    line_total: int
    substituted_from: str | None = None


class Issue(BaseModel):
    code: str  # STOCK_SHORT, STOCK_OUT, CREDIT_LIMIT, OVERDUE, DISCOUNT, ANOMALY, DUPLICATE, AMBIGUOUS
    severity: Literal["INFO", "CONFIRM", "APPROVAL", "BLOCK"]
    data: dict = {}


class Order(BaseModel):
    order_id: str
    retailer_id: str
    rep_id: str
    session_id: str
    status: OrderStatus = OrderStatus.DRAFT
    lines: list[OrderLine] = []
    extra_discount_pct: float = 0
    subtotal: int = 0
    discount: int = 0
    total: int = 0
    issues: list[Issue] = []
    readback_confirmed: bool = False
    approval_ids: list[str] = []
    delivery_date: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    placed_at: datetime | None = None
    cancel_until: datetime | None = None


class Approval(BaseModel):
    approval_id: str
    order_id: str
    type: Literal["CREDIT_LIMIT", "OVERDUE", "DISCOUNT"]
    details: dict = {}
    requested_by: str
    assigned_to: str
    status: Literal["PENDING", "APPROVED", "REJECTED"] = "PENDING"
    note: str = ""
    decided_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    decided_at: datetime | None = None

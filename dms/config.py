"""Demo rule thresholds. Mirrors the `config` collection; edit here or in Firestore."""
from pydantic import BaseModel


class Rules(BaseModel):
    overdue_days: int = 45
    max_extra_discount_pct: float = 2.0
    anomaly_multiplier: float = 3.0
    anomaly_max_cartons: int = 50
    duplicate_window_hours: int = 24
    duplicate_overlap: float = 0.7
    undo_minutes: int = 2
    match_min_score: float = 65  # PRD said 60; WRatio gives random words ~60 against short aliases
    match_ambiguous_gap: float = 10
    match_confident_score: float = 75


RULES = Rules()

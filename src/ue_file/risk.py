"""Risk scoring (pure functions)."""

from __future__ import annotations

from typing import Any

ACCEPTABLE = "ACCEPTABLE"
TOLERABLE = "TOLERABLE"
UNACCEPTABLE = "UNACCEPTABLE"


def score(severity: int, probability: int) -> int:
    """Return severity x probability."""
    return severity * probability


def level(value: int, acceptable_max: int = 4, unacceptable_min: int = 10) -> str:
    """Classify a score against the thresholds."""
    if value <= acceptable_max:
        return ACCEPTABLE
    if value >= unacceptable_min:
        return UNACCEPTABLE
    return TOLERABLE


def critical_tasks(hazards: list[dict[str, Any]]) -> set[str]:
    """Tasks linked to any hazard with severity >= 4."""
    return {t for h in hazards if h["severity"] >= 4 for t in h["tasks"]}

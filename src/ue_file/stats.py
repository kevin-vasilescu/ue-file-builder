"""Task statistics (standard library only)."""

from __future__ import annotations

import math
from statistics import NormalDist
from typing import Any

OUTCOMES = ("success", "difficulty", "close_call", "use_error", "assist", "not_attempted")


def wilson_interval(k: int, n: int, confidence: float = 0.95) -> tuple[float, float] | None:
    """Wilson score interval for k events in n trials."""
    if n == 0:
        return None
    z = NormalDist().inv_cdf(1 - (1 - confidence) / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def zero_event_upper_bound(n: int, confidence: float = 0.95) -> float | None:
    """Exact one-sided upper bound for 0 events in n trials."""
    if n == 0:
        return None
    return 1 - (1 - confidence) ** (1 / n)


def discovery_probability(p: float, n: int) -> float:
    """Chance of seeing an event at least once in n participants."""
    return 1 - (1 - p) ** n


def participants_needed(p: float, confidence: float) -> int:
    """Smallest n with discovery probability >= confidence."""
    return math.ceil(round(math.log(1 - confidence) / math.log(1 - p), 9))


def _rate(a: int, n: int) -> float | None:
    return None if n == 0 else a / n


def cell_stats(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Statistics for a list of result rows of one task."""
    counts = {o: 0 for o in OUTCOMES}
    for r in rows:
        counts[r["outcome"]] += 1
    n = len(rows) - counts["not_attempted"]
    events = counts["use_error"] + counts["assist"]
    if events == 0:
        bound = zero_event_upper_bound(n)
        interval = None if bound is None else (0.0, bound)
        method = "exact zero-event bound"
    else:
        interval = wilson_interval(events, n)
        method = "Wilson interval"
    return {
        "n": n,
        "counts": counts,
        "success_rate": _rate(counts["success"], n),
        "use_error_events": events,
        "use_error_rate": _rate(events, n),
        "anomalies": counts["close_call"] + counts["difficulty"],
        "interval": interval,
        "method": method,
    }

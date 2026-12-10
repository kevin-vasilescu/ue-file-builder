"""Recompute worked examples without importing the package."""

import math
import sys
from statistics import NormalDist


def wilson(k, n, c=0.95):
    z = NormalDist().inv_cdf(1 - (1 - c) / 2)
    p = k / n
    d = 1 + z * z / n
    m = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, m - h), min(1, m + h)


def need(p, c):
    return math.ceil(round(math.log(1 - c) / math.log(1 - p), 9))


checks = [
    ("discovery(0.1,15)", 1 - 0.9**15, 0.794109, 1e-6),
    ("discovery(0.31,5)", 1 - 0.69**5, 0.843597, 1e-6),
    ("bound(15)", 1 - 0.05 ** (1 / 15), 0.1810, 5e-5),
    ("bound(30)", 1 - 0.05 ** (1 / 30), 0.0950, 5e-5),
    ("bound(59)", 1 - 0.05 ** (1 / 59), 0.0495, 5e-5),
    ("bound(58)", 1 - 0.05 ** (1 / 58), 0.0503, 5e-5),
    ("bound(6)", 1 - 0.05 ** (1 / 6), 0.3930, 5e-5),
    ("wilson(1,15).lo", wilson(1, 15)[0], 0.0119, 5e-5),
    ("wilson(1,15).hi", wilson(1, 15)[1], 0.2982, 5e-5),
    ("wilson(1,6).lo", wilson(1, 6)[0], 0.0301, 5e-5),
    ("wilson(1,6).hi", wilson(1, 6)[1], 0.5635, 5e-5),
    ("wilson(0,6).hi", wilson(0, 6)[1], 0.3903, 5e-5),
]
for p, c, n in ((0.1, 0.95, 29), (0.31, 0.85, 6), (0.5, 0.5, 1), (0.1, 0.9, 22), (0.25, 0.99, 17), (0.05, 0.95, 59)):
    checks.append((f"needed({p},{c})", need(p, c), n, 0))
bad = 0
for name, got, want, tol in checks:
    ok = abs(got - want) <= tol
    bad += not ok
    print(f"{name:20} got={got:.6f} want={want} {'OK' if ok else 'MISMATCH'}")
sys.exit(1 if bad else 0)

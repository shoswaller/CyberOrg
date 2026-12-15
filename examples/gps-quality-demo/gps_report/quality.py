"""Classify GPS samples and summarize a single pass over CSV rows."""

from decimal import Decimal, ROUND_HALF_UP
from math import isfinite


def classify(row):
    fix = row.get("fix")
    if not isinstance(fix, str) or fix.strip() != "1":
        return "invalid"
    try:
        satellites = int(str(row.get("satellites")))
        hdop = float(row.get("hdop"))
    except (ValueError, TypeError, OverflowError):
        return "invalid"
    if satellites < 0 or not isfinite(hdop) or hdop < 0:
        return "invalid"
    return "good" if satellites >= 6 and hdop <= 2.0 else "weak"


def summarize(rows):
    counts = {"good": 0, "weak": 0, "invalid": 0}
    for row in rows:
        counts[classify(row)] += 1
    total = sum(counts.values())
    rate = Decimal(100 * counts["good"]) / total if total else Decimal(0)
    return {
        "total": total,
        **counts,
        "good_rate_pct": float(rate.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
    }

"""Shared helpers for the benchmark scripts. Owner: (8) Benchmark & Research Engineer.

Standard library only, so the benchmark runs without the app dependencies.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Iterable, Optional

ROOT = Path(__file__).resolve().parent.parent
PREDICTIONS = ROOT / "evaluation" / "predictions"
RESULTS = ROOT / "benchmark" / "results"

# Gemini API, paid tier, Standard, gemini-3.5-flash-lite, USD per 1M tokens.
# Source: https://ai.google.dev/gemini-api/docs/pricing (redirects to aistudio.google.com/docs/pricing),
# checked on 2026-11-30: input $0.30 (text / image / video / audio), output $2.50 (thinking included).
# The free tier is "Free of charge", so the team's own runs cost $0; the paid price is what a real
# deployment would pay. Pass --input-price / --output-price if the price changes.
PRICE_SOURCE = "https://ai.google.dev/gemini-api/docs/pricing (checked 2026-11-30)"
INPUT_PRICE_PER_M = 0.30
OUTPUT_PRICE_PER_M = 2.50


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def numbers(values: Iterable) -> list[float]:
    """Keeps real numbers only (None, strings and booleans are dropped)."""
    return [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]


def percentile(xs: list[float], q: float) -> Optional[float]:
    """Linear-interpolation percentile (same as numpy's default), q in [0, 100]."""
    if not xs:
        return None
    s = sorted(xs)
    pos = (len(s) - 1) * q / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def stats(values: Iterable) -> Optional[dict]:
    xs = numbers(values)
    if not xs:
        return None
    return {
        "n": len(xs),
        "mean": sum(xs) / len(xs),
        "median": percentile(xs, 50),
        "p90": percentile(xs, 90),
        "min": min(xs),
        "max": max(xs),
    }


def token_cost_usd(input_tokens: float, output_tokens: float,
                   input_price: float = INPUT_PRICE_PER_M, output_price: float = OUTPUT_PRICE_PER_M) -> float:
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def md_table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def fmt(x: Optional[float], digits: int = 2) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"

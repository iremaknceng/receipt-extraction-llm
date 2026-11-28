"""Comparison rules and metrics. Owner: (6) Evaluation Engineer.

Implements section 2 of data/etiketleme_kurallari.md (v1.2). Standard library only.

Rules:
  date     exact match after YYYY-MM-DD normalisation
  total    equal as numbers
  company  similarity >= 0.90 with `company` or any of `company_aliases`,
           OR one of them appears in the prediction as whole words (v1.2)
  address  similarity >= 0.90

Similarity is difflib.SequenceMatcher(None, a, b).ratio() on normalised text.
The threshold is fixed before measurement and must not be changed afterwards.
"""
from __future__ import annotations

import datetime as dt
import difflib
import math
import re
import unicodedata
from typing import Any, Iterable, Optional

FIELDS = ("company", "address", "date", "total")
SIMILARITY_THRESHOLD = 0.90  # FIXED before measurement (etiketleme_kurallari.md, section 2)

_TURKISH = str.maketrans(
    {
        "İ": "I", "ı": "I", "Ş": "S", "ş": "S", "Ğ": "G", "ğ": "G",
        "Ü": "U", "ü": "U", "Ö": "O", "ö": "O", "Ç": "C", "ç": "C",
    }
)
_NULL_STRINGS = {"", "null", "none", "n/a", "na", "-", "unknown"}


def is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in _NULL_STRINGS)


def normalize_text(value: Any) -> str:
    """Upper-case, Turkish letters simplified, punctuation removed, spaces collapsed.

    Combining marks are dropped too, so a decomposed 'İ' (I + dot) behaves like 'İ'.
    The same function is applied to the model output and to the ground truth.
    """
    if value is None:
        return ""
    text = str(value).translate(_TURKISH).upper()
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = "".join(c for c in text if not unicodedata.category(c).startswith("P"))
    return re.sub(r"\s+", " ", text).strip()


def similarity(a: Any, b: Any) -> float:
    return difflib.SequenceMatcher(None, normalize_text(a), normalize_text(b)).ratio()


def contains_words(text: Any, part: Any) -> bool:
    """True if normalised `part` appears in normalised `text` as whole words (rules v1.2, section 2)."""
    t, w = normalize_text(text), normalize_text(part)
    return bool(w) and f" {w} " in f" {t} "


def to_number(value: Any) -> Optional[float]:
    if is_missing(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except ValueError:
        return None


def to_iso_date(value: Any) -> Optional[str]:
    if is_missing(value):
        return None
    if isinstance(value, (dt.date, dt.datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value).strip()


def field_match(field: str, gold: dict, pred: dict) -> bool:
    """True if the prediction counts as correct for `field`.

    Both missing counts as correct (e.g. an unreadable date labelled null).
    """
    g, p = gold.get(field), pred.get(field)
    if is_missing(g) or is_missing(p):
        return is_missing(g) and is_missing(p)

    if field == "date":
        return to_iso_date(g) == to_iso_date(p)
    if field == "total":
        gn, pn = to_number(g), to_number(p)
        return gn is not None and pn is not None and abs(gn - pn) < 1e-6
    if field == "company":
        candidates = [g, *gold.get("company_aliases", [])]
        return any(similarity(c, p) >= SIMILARITY_THRESHOLD or contains_words(p, c)
                   for c in candidates)
    if field == "address":
        return similarity(g, p) >= SIMILARITY_THRESHOLD
    raise ValueError(f"unknown field: {field}")


def compare_receipt(gold: dict, pred: dict) -> dict[str, bool]:
    return {f: field_match(f, gold, pred) for f in FIELDS}


def wilson_interval(correct: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion. Useful with small test sets."""
    if n == 0:
        return (0.0, 0.0)
    p = correct / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def score(golds: list[dict], preds: list[dict]) -> dict:
    """Score aligned lists of ground truth and predictions.

    Per field: accuracy (+ Wilson 95% CI), precision, recall, F1.
      TP = gold present, prediction present and correct
      FP = prediction present and wrong
      FN = gold present and not correct (wrong or missing)
    Overall: micro F1 over all fields, and all-fields-correct count.
    """
    assert len(golds) == len(preds)
    n = len(golds)
    per_field = {f: {"correct": 0, "tp": 0, "fp": 0, "fn": 0} for f in FIELDS}
    all_correct = 0

    for gold, pred in zip(golds, preds):
        matches = compare_receipt(gold, pred)
        all_correct += all(matches.values())
        for f, ok in matches.items():
            c = per_field[f]
            gold_present = not is_missing(gold.get(f))
            pred_present = not is_missing(pred.get(f))
            c["correct"] += ok
            c["tp"] += gold_present and pred_present and ok
            c["fp"] += pred_present and not ok
            c["fn"] += gold_present and not ok

    result: dict = {"n": n, "fields": {}}
    for f, c in per_field.items():
        precision, recall, f1 = _prf(c["tp"], c["fp"], c["fn"])
        lo, hi = wilson_interval(c["correct"], n)
        result["fields"][f] = {
            "correct": c["correct"], "n": n,
            "accuracy": c["correct"] / n if n else 0.0, "ci_low": lo, "ci_high": hi,
            "precision": precision, "recall": recall, "f1": f1,
        }
    tp = sum(c["tp"] for c in per_field.values())
    fp = sum(c["fp"] for c in per_field.values())
    fn = sum(c["fn"] for c in per_field.values())
    precision, recall, f1 = _prf(tp, fp, fn)
    lo, hi = wilson_interval(all_correct, n)
    result["micro"] = {"precision": precision, "recall": recall, "f1": f1}
    result["all_correct"] = {
        "correct": all_correct, "n": n,
        "accuracy": all_correct / n if n else 0.0, "ci_low": lo, "ci_high": hi,
    }
    result["mean_field_accuracy"] = (
        sum(v["accuracy"] for v in result["fields"].values()) / len(FIELDS)
    )
    return result


def latency_stats(values: Iterable[Optional[float]]) -> Optional[dict]:
    xs = sorted(v for v in values if isinstance(v, (int, float)))
    if not xs:
        return None
    mid = len(xs) // 2
    median = xs[mid] if len(xs) % 2 else (xs[mid - 1] + xs[mid]) / 2
    return {"mean": sum(xs) / len(xs), "median": median, "max": xs[-1], "n": len(xs)}

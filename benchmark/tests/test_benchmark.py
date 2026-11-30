"""Tests for the benchmark scripts: no network, no API key. Run: python -m pytest benchmark"""
import json

import pytest

from benchmark import gain, latency_cost, manual_entry
from benchmark.common import percentile, stats, token_cost_usd
from evaluation.evaluate import load_gold


def test_percentile_and_stats():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([5], 90) == 5
    assert percentile([], 50) is None
    assert percentile([0, 10], 90) == pytest.approx(9.0)
    s = stats([3, 1, 2, None, "x", True])
    assert s == {"n": 3, "mean": 2.0, "median": 2, "p90": pytest.approx(2.8), "min": 1, "max": 3}
    assert stats([None]) is None


def test_token_cost():
    assert token_cost_usd(1_000_000, 0) == pytest.approx(0.30)
    assert token_cost_usd(0, 1_000_000) == pytest.approx(2.50)
    assert token_cost_usd(1000, 100, input_price=1, output_price=10) == pytest.approx(0.002)


def test_summarize_skips_failed_runs_and_splits_stages():
    rows = [
        {"latency_s": 5.0, "ocr_latency_s": 4.0, "input_tokens": 1000, "output_tokens": 100, "attempts": 1,
         "model": "m", "error": None},
        {"latency_s": 7.0, "ocr_latency_s": 5.0, "input_tokens": 2000, "output_tokens": 100, "attempts": 2,
         "model": "m", "error": None},
        {"id": "x", "error": "TimeoutError"},
    ]
    s = latency_cost.summarize(rows, 0.30, 2.50)
    assert (s["n"], s["failed"], s["retried"]) == (3, 1, 1)
    assert s["latency"]["mean"] == 6.0
    assert s["ocr_stage"]["mean"] == 4.5
    assert s["llm_stage"]["mean"] == 1.5
    assert s["cost_usd"]["mean"] == pytest.approx((1500 * 0.30 + 100 * 2.50) / 1e6)
    assert s["models"] == ["m"]


def test_latency_matches_evaluation_results():
    """The benchmark reads the same files as evaluation/, so the mean latency must be the same."""
    _, _, summaries = latency_cost.build_report(latency_cost.DEFAULT_RUNS, [], 0.30, 2.50)
    assert round(summaries[("sroie-subset100", "OCR+LLM")]["latency"]["mean"], 2) == 5.47
    assert round(summaries[("sroie-subset100", "VLM")]["latency"]["mean"], 2) == 2.64
    assert round(summaries[("turkish-test", "OCR+LLM")]["latency"]["mean"], 2) == 4.53
    assert round(summaries[("turkish-test", "VLM")]["latency"]["mean"], 2) == 2.02


@pytest.mark.parametrize("typed, expected", [
    ("06.11.2026", "2026-11-06"), ("6/11/2026", "2026-11-06"), ("2026-11-06", "2026-11-06"),
    ("31.02.2026", "31.02.2026"),
    ("27/11/26", "2026-11-27"), ("27.11.26", "2026-11-27"), ("dün", "dün"), ("", None),
])
def test_normalize_date(typed, expected):
    assert manual_entry.normalize_date(typed) == expected


@pytest.mark.parametrize("typed, expected", [
    ("850,00", "850.00"), ("*850,00 TL", "850.00"), ("1.234,50", "1234.50"), ("1,234.50", "1234.50"),
    ("850.00", "850.00"), ("599.99", "599.99"), ("-6,42", "-6.42"), ("", None),
])
def test_normalize_total(typed, expected):
    assert manual_entry.normalize_total(typed) == expected


def test_groups_are_fixed_and_disjoint():
    receipts = manual_entry.test_receipts()
    assert len(receipts) == len(load_gold("turkish-test")) == 17
    g1, g2 = manual_entry.assign_groups(receipts), manual_entry.assign_groups(receipts)
    assert [r["id"] for r in g1["manual"]] == [r["id"] for r in g2["manual"]]
    assert len(g1["manual"]) == 10 and len(g1["review"]) == 7
    assert not {r["id"] for r in g1["manual"]} & {r["id"] for r in g1["review"]}


def _fake_clock(*times):
    it = iter(times)
    return lambda: next(it)


def test_timed_manual_task_scores_typed_values():
    gold = {"id": "TR002", "image": "images/TR002.jpg", "company": "CEF LEAP GIDA SANAYİ VE TİC. LİMİTED ŞİRKETİ",
            "company_aliases": [], "address": "MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B",
            "date": "2026-11-22", "total": "850.00"}
    answers = iter(["CEF LEAP GIDA SANAYİ VE TİC. LİMİTED ŞİRKETİ", "MERKEZ MAH. EYÜP SULTAN CAD. NO 26/B",
                    "22.11.2026", "850,00"])
    row = manual_entry.timed_task("manual", gold, None, ask=lambda _: next(answers),
                                  clock=_fake_clock(10.0, 52.5), show=lambda _: None)
    assert row["seconds"] == 42.5
    assert row["date"] == "2026-11-22" and row["total"] == "850.00"
    assert row["all_correct"] == 1
    assert row["chars_typed"] == sum(len(x) for x in [gold["company"], gold["address"], "22.11.2026", "850,00"])


def test_timed_review_task_keeps_or_corrects_fields():
    gold = {"id": "T", "image": "x.jpg", "company": "ŞOK MARKETLER", "company_aliases": [],
            "address": "FATIH ISTANBUL", "date": "2026-11-06", "total": "440.00"}
    pred = {"company": "ŞOK MARKETLER", "address": "FATIH ISTANBUL", "date": "2020-11-06", "total": 440.0}
    answers = iter(["", "", "06.11.2026", ""])  # only the wrong date is corrected
    row = manual_entry.timed_task("review", gold, pred, ask=lambda _: next(answers),
                                  clock=_fake_clock(0.0, 12.0), show=lambda _: None)
    assert row["fields_changed"] == 1 and row["chars_typed"] == len("06.11.2026")
    assert row["date"] == "2026-11-06" and row["total"] == 440.0
    assert row["all_correct"] == 1 and row["seconds"] == 12.0


def test_gain_report_from_stopwatch_csv(tmp_path):
    csv_path = tmp_path / "timing.csv"
    groups = manual_entry.assign_groups(manual_entry.test_receipts())
    for mode, secs in (("manual", 60.0), ("review", 10.0)):
        for g in groups[mode]:
            manual_entry.append_row(csv_path, {
                "participant": "t", "mode": mode, "id": g["id"], "seconds": secs,
                "company": g["company"], "address": g["address"], "date": g["date"], "total": g["total"],
                "fields_changed": 0 if mode == "review" else "", "chars_typed": 50 if mode == "manual" else 0,
                **{f"{f}_correct": 1 for f in ("company", "address", "date", "total")},
                "all_correct": 1, "timestamp": "t"})
    md = gain.build(gain.load_timing(csv_path), hourly_wage=100.0, currency="TRY", input_price=0.30,
                    output_price=2.50)
    assert "| A. Manual entry (today) | 60.0 |" in md
    vlm_mean = latency_cost.summarize(
        [json.loads(x) for x in open(manual_entry.REVIEW_SOURCE, encoding="utf-8")], 0.30, 2.50)["latency"]["mean"]
    assert f"| B. VLM + human check (proposed) | {vlm_mean + 10:.1f} |" in md
    assert "13/17" in md and "6/17" in md  # same all-4-correct counts as evaluation/results/turkish-test
    assert "Labour cost per 1,000 receipts (TRY)" in md
    assert "| 1667 |" in md  # 60 s x 100 TRY/h / 3600 x 1000


def test_gain_without_stopwatch_rows_explains_what_to_run(tmp_path):
    with pytest.raises(SystemExit, match="manual_entry --mode manual"):
        gain.build(gain.load_timing(tmp_path / "missing.csv"), None, "TRY", 0.30, 2.50)


def test_rescore_uses_current_rules_and_keeps_typed_values():
    gold = {"id": "X1", "company": "A", "address": "B", "date": "2026-11-27", "total": "230.00"}
    row = {"id": "X1", "company": "A", "address": "B", "date": "27/11/26", "total": "230.00",
           "company_correct": "1", "address_correct": "1", "date_correct": "0", "total_correct": "1",
           "all_correct": "0", "seconds": "70"}
    out = gain.rescore([row], {"X1": gold})[0]
    assert out["date_correct"] == "1" and out["all_correct"] == "1"
    assert out["date"] == "27/11/26" and out["seconds"] == "70"

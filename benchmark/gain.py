"""Gain calculation: manual entry vs. the application, in seconds, keystrokes and money. Owner: (8)

Inputs (all measured by the team):
  benchmark/results/manual_timing.csv          stopwatch rows from benchmark/manual_entry.py
  evaluation/predictions/{ocr,vlm}_turkish-test.jsonl   pipeline latency, tokens and fields
  data/turkish/labels.jsonl                     ground truth

From the repository root, after the stopwatch runs:

    python -m benchmark.gain
    python -m benchmark.gain --hourly-wage 150 --currency TRY   # optional labour cost, cite your source

Writes benchmark/results/gain.md. How every figure is calculated is written under the tables.

Workflows compared, per receipt (Turkish test receipts, the target user's real receipts):
  A. manual          person types the 4 fields        time = measured manual time
  B. VLM + check     app extracts, person checks       time = VLM latency + measured review time
  C. VLM only        app extracts, nobody checks       time = VLM latency (accuracy shown next to it)
  D. OCR+LLM only    app extracts, nobody checks       time = OCR+LLM latency
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Optional

from benchmark.common import (
    INPUT_PRICE_PER_M, OUTPUT_PRICE_PER_M, PREDICTIONS, PRICE_SOURCE, RESULTS,
    fmt, md_table, read_jsonl, stats,
)
from benchmark.latency_cost import summarize
from benchmark import manual_entry
from benchmark.manual_entry import TIMING_CSV, TURKISH
from evaluation.metrics import FIELDS, compare_receipt, wilson_interval


def load_timing(path: Path) -> dict[str, list[dict]]:
    by_mode: dict[str, list[dict]] = {"manual": [], "review": []}
    if not path.exists():
        return by_mode
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by_mode.setdefault(r["mode"], []).append(r)
    return by_mode


def pipeline_accuracy(pred_path: Path) -> tuple[int, int]:
    """All-4-fields-correct count of a pipeline on turkish-test (same rules as evaluation/)."""
    golds = [r for r in read_jsonl(TURKISH / "labels.jsonl") if r.get("split") == "test"]
    preds = {r["id"]: r for r in read_jsonl(pred_path)}
    correct = 0
    for g in golds:
        p = preds.get(g["id"])
        if p is not None and not p.get("error"):
            correct += all(compare_receipt(g, p).values())
    return correct, len(golds)


def rescore(rows: list[dict], golds: dict[str, dict]) -> list[dict]:
    """Scores the stored values again with the current rules (the typed values and times are never changed).

    The CSV keeps the score computed during the run; scoring again here means a fix in the parsing rules
    (e.g. two-digit years) applies to every row in the same way.
    """
    out = []
    for r in rows:
        g = golds.get(r["id"])
        if g is None:
            out.append(r)
            continue
        values = {f: manual_entry.normalize_entry(f, r.get(f) or "") for f in FIELDS}
        ok = compare_receipt(g, values)
        out.append({**r, **{f"{f}_correct": str(int(ok[f])) for f in FIELDS}, "all_correct": str(int(all(ok.values())))})
    return out


def human_summary(rows: list[dict]) -> Optional[dict]:
    if not rows:
        return None
    s = stats(float(r["seconds"]) for r in rows)
    all_ok = sum(int(r["all_correct"]) for r in rows)
    chars = stats(int(r["chars_typed"]) for r in rows)
    changed = [int(r["fields_changed"]) for r in rows if r.get("fields_changed") not in ("", None)]
    return {
        "time": s, "n": len(rows), "all_correct": all_ok,
        "field_correct": {f: sum(int(r[f"{f}_correct"]) for r in rows) for f in FIELDS},
        "chars": chars, "fields_changed": sum(changed) if changed else None,
        "participants": sorted({r["participant"] for r in rows}),
    }


def pct(a: int, n: int) -> str:
    lo, hi = wilson_interval(a, n)
    return f"{a}/{n} ({100 * a / n:.0f}%, 95% CI {100 * lo:.0f}–{100 * hi:.0f}%)" if n else "n/a"


def build(timing: dict[str, list[dict]], hourly_wage: Optional[float], currency: str,
          input_price: float, output_price: float) -> str:
    golds = {g["id"]: g for g in read_jsonl(TURKISH / "labels.jsonl")}
    manual = human_summary(rescore(timing.get("manual", []), golds))
    review = human_summary(rescore(timing.get("review", []), golds))
    if manual is None or review is None:
        missing = [m for m, s in (("manual", manual), ("review", review)) if s is None]
        sys.exit(f"No stopwatch rows for: {', '.join(missing)}. Run first:\n"
                 + "\n".join(f"  python -m benchmark.manual_entry --mode {m} --participant <member no>"
                             for m in missing))

    vlm = summarize(read_jsonl(PREDICTIONS / "vlm_turkish-test.jsonl"), input_price, output_price)
    ocr = summarize(read_jsonl(PREDICTIONS / "ocr_turkish-test.jsonl"), input_price, output_price)
    vlm_ok, n_test = pipeline_accuracy(PREDICTIONS / "vlm_turkish-test.jsonl")
    ocr_ok, _ = pipeline_accuracy(PREDICTIONS / "ocr_turkish-test.jsonl")

    # VLM alone on exactly the receipts of each stopwatch group: fair comparison with A and B,
    # and how many VLM errors the reviewer caught.
    vlm_preds = {r["id"]: r for r in read_jsonl(PREDICTIONS / "vlm_turkish-test.jsonl")}

    def vlm_wrong(ids: list[str]) -> list[str]:
        return [i for i in ids if i in golds and not (i in vlm_preds and not vlm_preds[i].get("error")
                                                       and all(compare_receipt(golds[i], vlm_preds[i]).values()))]

    review_rows = rescore(timing.get("review", []), golds)
    manual_ids = [r["id"] for r in timing.get("manual", [])]
    review_ids = [r["id"] for r in review_rows]
    vlm_wrong_review = vlm_wrong(review_ids)
    caught = [r["id"] for r in review_rows if r["id"] in vlm_wrong_review and r["all_correct"] == "1"]
    vlm_ok_manual = len(manual_ids) - len(vlm_wrong(manual_ids))
    vlm_ok_review = len(review_ids) - len(vlm_wrong_review)

    t_manual = manual["time"]["mean"]
    t_review = review["time"]["mean"]
    t_vlm = vlm["latency"]["mean"]
    t_ocr = ocr["latency"]["mean"]
    cost_vlm = vlm["cost_usd"]["mean"]
    cost_ocr = ocr["cost_usd"]["mean"]

    workflows = [
        ("A. Manual entry (today)", t_manual, 0.0, pct(manual["all_correct"], manual["n"]),
         fmt(manual["chars"]["mean"], 0)),
        ("B. VLM + human check (proposed)", t_vlm + t_review, cost_vlm, pct(review["all_correct"], review["n"]),
         fmt(review["chars"]["mean"], 0)),
        ("C. VLM only, no check", t_vlm, cost_vlm, pct(vlm_ok, n_test), "0"),
        ("D. OCR+LLM only, no check", t_ocr, cost_ocr, pct(ocr_ok, n_test), "0"),
    ]
    rows = []
    for name, t, cost, acc, chars in workflows:
        saved = t_manual - t
        row = [name, fmt(t, 1), fmt(saved, 1) if name[0] != "A" else "–",
               f"{100 * saved / t_manual:.0f}%" if name[0] != "A" else "–",
               fmt(saved * 1000 / 3600, 1) if name[0] != "A" else "–",
               f"{cost * 1000:.2f}", acc, chars]
        if hourly_wage is not None:
            row.append(f"{t * hourly_wage / 3600 * 1000:.0f}")
        rows.append(row)

    header = ["Workflow (per receipt)", "Time (s)", "Saved vs A (s)", "Saved vs A (%)",
              "Hours saved per 1,000 receipts", "API cost per 1,000 receipts (USD)",
              "All 4 fields correct", "Characters typed (mean)"]
    if hourly_wage is not None:
        header.append(f"Labour cost per 1,000 receipts ({currency})")

    b_time = t_vlm + t_review
    lines = [
        "# Gain and value: manual entry vs. the application",
        "",
        "Generated by `python -m benchmark.gain`. Do not edit by hand.",
        "",
        md_table(header, rows),
        "",
        "## Measured inputs",
        "",
        md_table(["Input", "Value", "Source"], [
            ["Manual entry time per receipt", f"mean {fmt(t_manual, 1)} s, median {fmt(manual['time']['median'], 1)} s "
             f"(n = {manual['n']} receipts, participants {', '.join(manual['participants'])})",
             "benchmark/results/manual_timing.csv, mode manual"],
            ["Review time per receipt (check VLM output)", f"mean {fmt(t_review, 1)} s, median "
             f"{fmt(review['time']['median'], 1)} s (n = {review['n']}, fields corrected: {review['fields_changed']})",
             "benchmark/results/manual_timing.csv, mode review"],
            ["VLM latency per receipt", f"mean {fmt(t_vlm, 2)} s (n = {vlm['latency']['n']})",
             "evaluation/predictions/vlm_turkish-test.jsonl"],
            ["OCR+LLM latency per receipt", f"mean {fmt(t_ocr, 2)} s (n = {ocr['latency']['n']})",
             "evaluation/predictions/ocr_turkish-test.jsonl"],
            ["VLM alone on the same receipts", f"manual group {pct(vlm_ok_manual, len(manual_ids))}; "
             f"review group {pct(vlm_ok_review, len(review_ids))}",
             "evaluation/predictions/vlm_turkish-test.jsonl, same rules as evaluation/"],
            ["VLM errors caught in review", f"{len(caught)} of {len(vlm_wrong_review)} receipts with a wrong field"
             + (f" (wrong: {', '.join(vlm_wrong_review)})" if vlm_wrong_review else ""),
             "manual_timing.csv (review) vs evaluation/predictions/vlm_turkish-test.jsonl"],
            ["API cost per receipt", f"VLM ${cost_vlm:.6f}, OCR+LLM ${cost_ocr:.6f}",
             f"tokens x price; price ${input_price:.2f} / ${output_price:.2f} per 1M input / output tokens, "
             f"{PRICE_SOURCE}"],
        ]),
        "",
        "## How each figure is calculated",
        "",
        "- Time A = mean of the stopwatch times in `manual` mode (photo opened -> last field confirmed).",
        f"- Time B = mean VLM latency + mean stopwatch time in `review` mode = {fmt(t_vlm, 2)} + {fmt(t_review, 2)} "
        f"= {fmt(b_time, 2)} s.",
        "- A, B and C/D use different receipt sets; compare B with \"VLM alone on the same receipts\" (review group) "
        "to see what the human check added.",
        "- Time C / D = mean pipeline latency on the 17 Turkish test receipts (no person involved).",
        "- Saved vs A (s) = Time A - time of the workflow; Saved (%) = saved / Time A x 100.",
        "- Hours saved per 1,000 receipts = saved seconds x 1,000 / 3,600.",
        "- API cost per 1,000 receipts = mean (input tokens x input price + output tokens x output price) / 1,000,000 "
        "x 1,000. Manual entry has no API cost.",
        "- All 4 fields correct: A and B are scored on the values the person finally entered (scored again from the CSV with the current rules), C and D on the pipeline "
        "output; all with the same rules as `evaluation/metrics.py` (rules v1.2). 95% Wilson interval, because the sets "
        "are small.",
        "- Characters typed = keystrokes the person needed for the 4 fields (A) or for corrections only (B): the manual "
        "steps the application removes.",
        "- A and B use different receipts (fixed split, seed 42), so the reviewer has not seen the receipt before. "
        "The groups are small (10 and 7 receipts): treat the result as an estimate for these receipts.",
    ]
    if hourly_wage is not None:
        lines.append(f"- Labour cost per 1,000 receipts = time x {hourly_wage:g} {currency} per hour / 3,600 x 1,000 "
                     "(API cost not included in this column). The hourly wage is an assumption given with "
                     "--hourly-wage; cite its source in the report.")
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--timing", type=Path, default=TIMING_CSV)
    ap.add_argument("--hourly-wage", type=float, default=None, help="optional, for a labour-cost column")
    ap.add_argument("--currency", default="TRY")
    ap.add_argument("--input-price", type=float, default=INPUT_PRICE_PER_M)
    ap.add_argument("--output-price", type=float, default=OUTPUT_PRICE_PER_M)
    ap.add_argument("--out", type=Path, default=RESULTS / "gain.md")
    args = ap.parse_args(argv)

    md = build(load_timing(args.timing), args.hourly_wage, args.currency, args.input_price, args.output_price)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(md)
    print(f"Saved {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()

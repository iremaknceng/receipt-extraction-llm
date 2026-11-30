"""Latency and API cost per receipt for both pipelines. Owner: (8) Benchmark & Research Engineer.

Reads the prediction files that the evaluation runs saved (they contain latency_s, ocr_latency_s,
input_tokens, output_tokens, attempts and error for every receipt) and writes:

    benchmark/results/latency_cost.md    table for the report (Implementation and Results, Gain and Value)
    benchmark/results/latency_cost.csv   same numbers, full precision

From the repository root:

    python -m benchmark.latency_cost

No API key and no network needed: every number comes from the team's own measured runs
(evaluation/predictions/*.jsonl). Cost = tokens x Gemini paid-tier price (see benchmark/common.py).

Definitions
  latency      latency_s of a receipt = whole pipeline call, retries included
               (OCR+LLM: EasyOCR on the local computer + Gemini call; VLM: one Gemini call)
  OCR stage    ocr_latency_s (OCR+LLM only); LLM stage = latency_s - ocr_latency_s
  cost         (input_tokens x input price + output_tokens x output price) / 1,000,000, per receipt
  failed runs  rows with an `error` are counted but left out of latency, token and cost statistics
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from benchmark.common import (
    INPUT_PRICE_PER_M, OUTPUT_PRICE_PER_M, PREDICTIONS, PRICE_SOURCE, RESULTS,
    fmt, md_table, numbers, read_jsonl, stats, token_cost_usd, write_csv,
)

# (test set, method label, prediction file); extraction runs on the two evaluation sets
DEFAULT_RUNS = [
    ("sroie-subset100", "OCR+LLM", PREDICTIONS / "ocr_sroie-subset100.jsonl"),
    ("sroie-subset100", "VLM", PREDICTIONS / "vlm_sroie-subset100.jsonl"),
    ("turkish-test", "OCR+LLM", PREDICTIONS / "ocr_turkish-test.jsonl"),
    ("turkish-test", "VLM", PREDICTIONS / "vlm_turkish-test.jsonl"),
]
# question-answering runs: latency only (these files have no token counts)
DEFAULT_QA_RUNS = [
    ("qa (24 questions)", "OCR+LLM", PREDICTIONS / "qa_ocr.jsonl"),
    ("qa (24 questions)", "VLM", PREDICTIONS / "qa_vlm.jsonl"),
]


def summarize(rows: list[dict], input_price: float, output_price: float) -> dict:
    ok = [r for r in rows if not r.get("error")]
    with_tokens = [r for r in ok if numbers([r.get("input_tokens")]) and numbers([r.get("output_tokens")])
                   and (r["input_tokens"] or r["output_tokens"])]
    llm_stage = [r["latency_s"] - r["ocr_latency_s"] for r in ok
                 if numbers([r.get("latency_s")]) and numbers([r.get("ocr_latency_s")])]
    costs = [token_cost_usd(r["input_tokens"], r["output_tokens"], input_price, output_price)
             for r in with_tokens]
    attempts = numbers(r.get("attempts") for r in ok)
    models = sorted({r["model"] for r in ok if r.get("model")})
    return {
        "n": len(rows),
        "failed": len(rows) - len(ok),
        "latency": stats(r.get("latency_s") for r in ok),
        "ocr_stage": stats(r.get("ocr_latency_s") for r in ok),
        "llm_stage": stats(llm_stage),
        "input_tokens": stats(r["input_tokens"] for r in with_tokens),
        "output_tokens": stats(r["output_tokens"] for r in with_tokens),
        "cost_usd": stats(costs),
        "n_cost": len(costs),
        "retried": sum(1 for a in attempts if a > 1),
        "models": models,
    }


def _mean(s: dict | None, key: str = "mean") -> float | None:
    return None if s is None else s[key]


def build_report(runs, qa_runs, input_price: float, output_price: float) -> tuple[str, list[list], dict]:
    summaries: dict[tuple[str, str], dict] = {}
    for set_name, method, path in [*runs, *qa_runs]:
        if not Path(path).exists():
            print(f"skipping {set_name} / {method}: {path} not found", file=sys.stderr)
            continue
        summaries[(set_name, method)] = summarize(read_jsonl(Path(path)), input_price, output_price)

    lat_rows, cost_rows, csv_rows = [], [], []
    for (set_name, method), s in summaries.items():
        lat = s["latency"]
        lat_rows.append([
            set_name, method, f"{s['n'] - s['failed']}/{s['n']}",
            fmt(_mean(lat)), fmt(_mean(lat, "median")), fmt(_mean(lat, "p90")),
            f"{fmt(_mean(lat, 'min'))} – {fmt(_mean(lat, 'max'))}",
            fmt(_mean(s["ocr_stage"])), fmt(_mean(s["llm_stage"])),
        ])
        if s["n_cost"]:
            c = s["cost_usd"]
            cost_rows.append([
                set_name, method, s["n_cost"],
                fmt(_mean(s["input_tokens"]), 0), fmt(_mean(s["output_tokens"]), 0),
                f"{c['mean'] * 100:.4f}", f"{c['mean'] * 1000:.3f}", s["retried"], ", ".join(s["models"]),
            ])
        csv_rows.append([
            set_name, method, s["n"], s["failed"],
            *(_mean(lat, k) for k in ("mean", "median", "p90", "min", "max")),
            _mean(s["ocr_stage"]), _mean(s["llm_stage"]),
            _mean(s["input_tokens"]), _mean(s["output_tokens"]),
            _mean(s["cost_usd"]), s["retried"], " ".join(s["models"]),
        ])

    md = [
        "# Benchmark: latency and cost per receipt",
        "",
        "Generated by `python -m benchmark.latency_cost` from the measured prediction files in "
        "`evaluation/predictions/`. Do not edit by hand.",
        "",
        "## Latency (seconds per receipt)",
        "",
        md_table(["Test set", "Method", "Runs OK", "Mean", "Median", "p90", "Min – max",
                  "OCR stage mean", "LLM stage mean"], lat_rows),
        "",
        "OCR stage = EasyOCR on the local computer (`ocr_latency_s`); LLM stage = rest of the call "
        "(Gemini API, network included). VLM has no OCR stage. Failed runs are left out.",
        "",
        "## Tokens and API cost per receipt",
        "",
        md_table(["Test set", "Method", "Receipts", "Input tokens (mean)", "Output tokens (mean)",
                  "Cost per receipt (US cents)", "Cost per 1,000 receipts (USD)", "Receipts with retry",
                  "Model"], cost_rows),
        "",
        f"Price: ${input_price:.2f} per 1M input tokens, ${output_price:.2f} per 1M output tokens "
        f"(Gemini API paid tier, Standard). Source: {PRICE_SOURCE}.",
        "The team's runs used the free tier, so they cost $0; the table shows what the same calls cost "
        "on the paid tier. EasyOCR runs locally and has no API cost.",
        "Cost per 1,000 receipts = mean cost per receipt x 1,000.",
        "",
    ]
    header = ["set", "method", "n", "failed", "latency_mean_s", "latency_median_s", "latency_p90_s",
              "latency_min_s", "latency_max_s", "ocr_stage_mean_s", "llm_stage_mean_s",
              "input_tokens_mean", "output_tokens_mean", "cost_usd_mean", "receipts_with_retry", "model"]
    return "\n".join(md), [header, *csv_rows], summaries


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input-price", type=float, default=INPUT_PRICE_PER_M, help="USD per 1M input tokens")
    ap.add_argument("--output-price", type=float, default=OUTPUT_PRICE_PER_M, help="USD per 1M output tokens")
    ap.add_argument("--out-dir", type=Path, default=RESULTS)
    args = ap.parse_args(argv)

    md, csv_rows, _ = build_report(DEFAULT_RUNS, DEFAULT_QA_RUNS, args.input_price, args.output_price)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "latency_cost.md").write_text(md, encoding="utf-8")
    write_csv(args.out_dir / "latency_cost.csv", csv_rows[0], csv_rows[1:])
    print(md)
    print(f"\nSaved {args.out_dir / 'latency_cost.md'} and latency_cost.csv", file=sys.stderr)


if __name__ == "__main__":
    main()

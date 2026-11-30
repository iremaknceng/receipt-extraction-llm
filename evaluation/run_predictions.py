"""Run a pipeline over a test set and save its predictions (input of evaluate.py).

From the repository root:

    python -m evaluation.run_predictions --method ocr --set sroie-subset100
    python -m evaluation.run_predictions --method vlm --set sroie-subset100

Output: evaluation/predictions/<method>_<set>.jsonl (one receipt per line) with the
extracted fields plus latency_s, tokens, model, attempts and `error`.

Failed receipts (API busy, timeout, invalid JSON) are saved with an `error` and are
NOT silently counted as model mistakes by you: run the same command again with
--resume. It keeps the successful receipts and only re-runs the failed ones.
If a receipt still has an `error` at the end, evaluate.py counts it as wrong.

SROIE images are not in the repo: download them first (see data/README.md).
Needs GEMINI_API_KEY in .env. Owner: (6) Evaluation Engineer.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from evaluation.evaluate import DATA, ROOT, SETS, load_gold, read_jsonl


def image_path(row: dict) -> Path:
    base = DATA / "turkish" if row["id"].startswith("TR") else DATA
    return base / row["image"]


def get_pipeline(method: str):
    """Returns the pipeline function that gives the detailed result dict."""
    if method == "ocr":
        from app.ocr_pipeline.pipeline import run_ocr_pipeline_detailed
        return run_ocr_pipeline_detailed
    from app.vlm_pipeline.pipeline import run_vlm_pipeline_detailed
    return run_vlm_pipeline_detailed


def to_row(receipt_id: str, details: dict) -> dict:
    row = {"id": receipt_id, **details["receipt"]}
    for key in ("latency_s", "ocr_latency_s", "attempts", "input_tokens", "output_tokens", "model"):
        if key in details:
            row[key] = details[key]
    row["error"] = details.get("error")
    return row


def save(path: Path, golds: list[dict], rows: dict[str, dict]) -> None:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for g in golds:
            if g["id"] in rows:
                f.write(json.dumps(rows[g["id"]], ensure_ascii=False) + "\n")
    tmp.replace(path)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--method", required=True, choices=["ocr", "vlm"])
    ap.add_argument("--set", required=True, choices=SETS)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--resume", action="store_true",
                    help="keep successful receipts in the output file, re-run missing and failed ones")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="seconds to wait between receipts (free tier: 15 requests/minute -> use 5)")
    ap.add_argument("--limit", type=int, default=None, help="only the first N receipts (quick test)")
    args = ap.parse_args(argv)

    load_dotenv(ROOT / ".env")
    run = get_pipeline(args.method)
    golds = load_gold(args.set)[: args.limit]
    out = args.out or ROOT / "evaluation" / "predictions" / f"{args.method}_{args.set}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    rows: dict[str, dict] = {}
    if args.resume and out.exists():
        rows = {r["id"]: r for r in read_jsonl(out)}

    for i, g in enumerate(golds, 1):
        old = rows.get(g["id"])
        if old is not None and not old.get("error"):
            continue
        path = image_path(g)
        try:
            details = run(path.read_bytes())
            row = to_row(g["id"], details)
        except Exception as e:  # e.g. image file missing
            row = {"id": g["id"], "error": f"{type(e).__name__}: {e}"}
        rows[g["id"]] = row
        save(out, golds, rows)  # saved after every receipt, so nothing is lost
        time.sleep(args.delay)  # outside the timed pipeline call, latency is not affected
        print(f"[{i}/{len(golds)}] {g['id']} {row.get('latency_s', '')}s {row.get('error') or 'ok'}",
              file=sys.stderr)

    failed = [r["id"] for r in rows.values() if r.get("error")]
    print(f"Saved {out}", file=sys.stderr)
    if failed:
        print(f"{len(failed)} receipts failed: {failed[:10]}. Run again with --resume to retry them.",
              file=sys.stderr)


if __name__ == "__main__":
    main()

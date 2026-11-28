"""Run a pipeline over a test set and save its predictions (input of evaluate.py).

From the repository root:

    python -m evaluation.run_predictions --method ocr --set sroie-subset100
    python -m evaluation.run_predictions --method vlm --set sroie-subset100

Output: evaluation/predictions/<method>_<set>.jsonl (one receipt per line, with the
measured latency). The file is written after every receipt, and --resume skips
receipts already done, so an API failure does not cost the finished calls again.

SROIE images are not in the repo: download them first (see data/README.md).
Owner: (6) Evaluation Engineer.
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
    if method == "ocr":
        from app.ocr_pipeline.pipeline import run_ocr_pipeline
        return run_ocr_pipeline
    from app.vlm_pipeline.pipeline import run_vlm_pipeline
    return run_vlm_pipeline


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--method", required=True, choices=["ocr", "vlm"])
    ap.add_argument("--set", required=True, choices=SETS)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--resume", action="store_true", help="skip receipts already in the output file")
    ap.add_argument("--limit", type=int, default=None, help="only the first N receipts (quick test)")
    args = ap.parse_args(argv)

    load_dotenv(ROOT / ".env")
    run = get_pipeline(args.method)
    golds = load_gold(args.set)[: args.limit]
    out = args.out or ROOT / "evaluation" / "predictions" / f"{args.method}_{args.set}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    done = {r["id"] for r in read_jsonl(out)} if args.resume and out.exists() else set()
    mode = "a" if args.resume else "w"
    with open(out, mode, encoding="utf-8") as f:
        for i, g in enumerate(golds, 1):
            if g["id"] in done:
                continue
            row = {"id": g["id"]}
            path = image_path(g)
            start = time.perf_counter()
            try:
                receipt = run(path.read_bytes())
                row.update(receipt.model_dump(mode="json"))
            except Exception as e:  # keep going; evaluate.py counts this receipt as wrong
                row["error"] = f"{type(e).__name__}: {e}"
            row["latency_s"] = round(time.perf_counter() - start, 3)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{i}/{len(golds)}] {g['id']} {row['latency_s']}s {row.get('error', '')}", file=sys.stderr)
    print(f"Saved {out}", file=sys.stderr)


if __name__ == "__main__":
    main()

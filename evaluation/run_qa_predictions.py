"""Ask the questions of data/qa/questions.jsonl to a pipeline and save its answers.

From the repository root:

    python -m evaluation.run_qa_predictions --method ocr
    python -m evaluation.run_qa_predictions --method vlm

Output: evaluation/predictions/qa_<method>.jsonl (qid, answer, evidence, latency, error).
Failed questions (API busy ...) are saved with an `error`; run the same command again
with --resume to re-run only those. Owner: (6) Evaluation Engineer.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from evaluation.evaluate import DATA, ROOT, read_jsonl
from evaluation.qa import load_questions
from evaluation.run_predictions import get_pipeline


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--method", required=True, choices=["ocr", "vlm"])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="seconds to wait between receipts (free tier: 15 requests/minute -> use 5)")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)

    load_dotenv(ROOT / ".env")
    run = get_pipeline(args.method)
    questions = load_questions()[: args.limit]
    out = args.out or ROOT / "evaluation" / "predictions" / f"qa_{args.method}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    rows = {r["qid"]: r for r in read_jsonl(out)} if args.resume and out.exists() else {}
    for i, q in enumerate(questions, 1):
        old = rows.get(q["qid"])
        if old is not None and not old.get("error"):
            continue
        image = DATA / "turkish" / "images" / f"{q['receipt_id']}.jpg"
        try:
            details = run(image.read_bytes(), question=q["question"])
            receipt = details["receipt"]
            row = {"qid": q["qid"], "answer": receipt.get("answer"), "evidence": receipt.get("evidence"),
                   "latency_s": details.get("latency_s"), "error": details.get("error")}
        except Exception as e:
            row = {"qid": q["qid"], "error": f"{type(e).__name__}: {e}"}
        rows[q["qid"]] = row
        with open(out.with_suffix(".tmp"), "w", encoding="utf-8") as f:
            for qq in questions:
                if qq["qid"] in rows:
                    f.write(json.dumps(rows[qq["qid"]], ensure_ascii=False) + "\n")
        out.with_suffix(".tmp").replace(out)
        time.sleep(args.delay)
        print(f"[{i}/{len(questions)}] {q['qid']} {row.get('error') or 'ok'}", file=sys.stderr)

    failed = [r["qid"] for r in rows.values() if r.get("error")]
    if failed:
        print(f"{len(failed)} questions failed: {failed}. Run again with --resume.", file=sys.stderr)


if __name__ == "__main__":
    main()

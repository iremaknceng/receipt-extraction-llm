"""Question-answering evaluation (data/qa/questions.jsonl). Owner: (6) Evaluation Engineer.

Scoring rules (data/qa/README.md, fixed before measuring):
  number  first number in the answer, parsed like `total`, equals one of `accepted`
  text    one of `accepted` appears in the answer as whole words
          (same normalisation as `company`)
  none    the answer is empty / null (the information is not on the receipt)

Results are reported as raw counts, because the set is small (24 questions).

    python -m evaluation.qa --pred "OCR+LLM=evaluation/predictions/qa_ocr.jsonl" \
                            --pred "VLM=evaluation/predictions/qa_vlm.jsonl"

Prediction file: one JSON object per line with `qid`, `answer`, optional `error`.
A question with no prediction, or with `error`, counts as wrong.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from app.extraction.schema import parse_amount
from evaluation.metrics import contains_words, is_missing, latency_stats, wilson_interval

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "qa" / "questions.jsonl"
FIRST_NUMBER = re.compile(r"-?\d+(?:[.,]\d+)*")


def load_questions(path: Path = QUESTIONS) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def first_number(answer: Any) -> float | None:
    if isinstance(answer, (int, float)) and not isinstance(answer, bool):
        return float(answer)
    match = FIRST_NUMBER.search(str(answer))
    return parse_amount(match.group()) if match else None


def answer_correct(question: dict, answer: Any) -> bool:
    kind = question["answer_type"]
    if kind == "none":
        return is_missing(answer)
    if is_missing(answer):
        return False
    if kind == "number":
        value = first_number(answer)
        if value is None:
            return False
        return any(abs(value - float(a)) < 1e-6 for a in question["accepted"])
    if kind == "text":
        return any(contains_words(answer, a) for a in question["accepted"])
    raise ValueError(f"unknown answer_type: {kind}")


def score_qa(questions: list[dict], preds_by_qid: dict[str, dict]) -> dict:
    """Raw counts: answerable / unanswerable, and per answer type."""
    out = {"answerable": [0, 0], "unanswerable": [0, 0], "by_type": {}, "wrong": [], "errors": 0}
    for q in questions:
        pred = preds_by_qid.get(q["qid"], {"error": "no prediction"})
        failed = bool(pred.get("error"))
        ok = False if failed else answer_correct(q, pred.get("answer"))
        group = out["unanswerable"] if q["answer_type"] == "none" else out["answerable"]
        group[0] += ok
        group[1] += 1
        t = out["by_type"].setdefault(q["answer_type"], [0, 0])
        t[0] += ok
        t[1] += 1
        out["errors"] += failed
        if not ok:
            out["wrong"].append({"qid": q["qid"], "receipt_id": q["receipt_id"], "question": q["question"],
                                 "expected": q["answer"], "got": pred.get("answer"),
                                 "error": pred.get("error")})
    out["latency"] = latency_stats(p.get("latency_s") for p in preds_by_qid.values())
    return out


def frac(c: list[int]) -> str:
    return f"{c[0]} / {c[1]}"


def report(scores: dict[str, dict]) -> str:
    names = list(scores)
    rows = [
        ["Answerable questions correct", *[frac(scores[m]["answerable"]) for m in names]],
        ["Unanswerable questions correctly left empty", *[frac(scores[m]["unanswerable"]) for m in names]],
    ]
    for kind in ("number", "text", "none"):
        rows.append([f"  of which {kind}", *[frac(scores[m]["by_type"].get(kind, [0, 0])) for m in names]])
    rows.append(["Failed runs (API error)", *[str(scores[m]["errors"]) for m in names]])
    lines = ["| Metric | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    out = ["# Question answering (24 questions, 14 Turkish test receipts)\n", *lines, "\n# Wrong answers\n"]
    for m in names:
        out.append(f"\n## {m}\n")
        for w in scores[m]["wrong"]:
            tail = f" — run error: `{w['error']}`" if w["error"] else ""
            out.append(f"- **{w['qid']}** ({w['receipt_id']}) {w['question']} — expected: `{w['expected']}` — got: `{w['got']}`{tail}")
    return "\n".join(out) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pred", action="append", required=True, metavar="NAME=FILE")
    ap.add_argument("--out", type=Path, default=ROOT / "evaluation" / "results" / "qa")
    args = ap.parse_args(argv)

    questions = load_questions()
    scores = {}
    for spec in args.pred:
        name, _, file = spec.partition("=")
        if not file:
            ap.error(f"--pred must look like NAME=FILE, got {spec!r}")
        with open(file, encoding="utf-8-sig") as f:
            preds = {r["qid"]: r for r in (json.loads(l) for l in f if l.strip())}
        missing = [q["qid"] for q in questions if q["qid"] not in preds]
        if missing:
            print(f"[{name}] WARNING: no prediction for {missing} (counted as wrong)", file=sys.stderr)
        scores[name] = score_qa(questions, preds)

    text = report(scores)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "qa_results.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()

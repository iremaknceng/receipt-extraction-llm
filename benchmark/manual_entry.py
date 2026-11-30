"""Stopwatch for the gain calculation: how long does a person need per receipt? Owner: (8)

Two timed tasks on the Turkish test receipts (data/turkish/, personal data already masked):

  manual  the person reads the receipt photo and types company, address, date and total
          (what the user does today without the application)
  review  the person sees the VLM pipeline's measured output for the receipt
          (evaluation/predictions/vlm_turkish-test.jsonl), checks it against the photo,
          presses Enter to keep a field or types the correct value
          (what the user does with the application)

Each receipt is used in only one task, so the person never reviews a receipt they already typed:
the 17 test receipts are shuffled with seed 42, the first 10 go to `manual`, the other 7 to `review`.

From the repository root (takes about 15 minutes in total):

    python -m benchmark.manual_entry --mode manual --participant 8
    python -m benchmark.manual_entry --mode review --participant 8

--participant is a member number or initials, never a full name. The timer starts when you press
Enter (the photo opens at the same moment) and stops when you confirm the last field. Every receipt
is saved at once to benchmark/results/manual_timing.csv; add --resume to continue after a break.
Then run `python -m benchmark.gain`.

Typing rules: date as on the receipt (06.11.2026, 06/11/2026 or 2026-11-06), total as on the
receipt (850,00 or 1.234,50 or 850.00). Type the company and address as you would into a form.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Optional

from benchmark.common import PREDICTIONS, RESULTS, ROOT, read_jsonl
from evaluation.metrics import FIELDS, compare_receipt

TURKISH = ROOT / "data" / "turkish"
TIMING_CSV = RESULTS / "manual_timing.csv"
REVIEW_SOURCE = PREDICTIONS / "vlm_turkish-test.jsonl"
SEED = 42
N_MANUAL = 10

CSV_HEADER = ["participant", "mode", "id", "seconds", *FIELDS, "fields_changed", "chars_typed",
              *(f"{f}_correct" for f in FIELDS), "all_correct", "timestamp"]


def test_receipts() -> list[dict]:
    rows = [r for r in read_jsonl(TURKISH / "labels.jsonl") if r.get("split") == "test"]
    return sorted(rows, key=lambda r: r["id"])


def assign_groups(receipts: list[dict], seed: int = SEED, n_manual: int = N_MANUAL) -> dict[str, list[dict]]:
    """Fixed, disjoint receipt groups for the two tasks."""
    shuffled = receipts[:]
    random.Random(seed).shuffle(shuffled)
    return {"manual": shuffled[:n_manual], "review": shuffled[n_manual:]}


def normalize_date(text: str) -> Optional[str]:
    """06.11.2026 / 06/11/2026 / 06-11-2026 / 06/11/26 / 2026-11-06 -> 2026-11-06; anything else kept as typed.

    A two-digit year (as printed on some Turkish receipts, e.g. "27/11/26") is read as 20yy.
    """
    t = text.strip()
    if not t:
        return None
    m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})", t)
    if m:
        d, mo, y = (int(x) for x in m.groups())
        if len(m.group(3)) == 2:
            y += 2000
    else:
        m = re.fullmatch(r"(\d{4})[./-](\d{1,2})[./-](\d{1,2})", t)
        if not m:
            return t
        y, mo, d = (int(x) for x in m.groups())
    try:
        return dt.date(y, mo, d).isoformat()
    except ValueError:
        return t


def normalize_total(text: str) -> Optional[str]:
    """850,00 / 1.234,50 / 1,234.50 / 850.00 / *850,00 TL -> plain number string; else kept as typed."""
    t = re.sub(r"[^\d,.\-]", "", text.strip())
    if not t:
        return text.strip() or None
    if "," in t and "." in t:  # the last separator is the decimal one
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        return f"{float(t):.2f}"
    except ValueError:
        return text.strip()


def normalize_entry(field: str, text: str) -> Optional[str]:
    if field == "date":
        return normalize_date(text)
    if field == "total":
        return normalize_total(text)
    return text.strip() or None


def open_image(path: Path) -> None:
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        elif os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        print(f"Could not open the image. Open it yourself: {path}")


def timed_task(mode: str, gold: dict, pred: Optional[dict], ask: Callable[[str], str] = input,
               clock: Callable[[], float] = time.perf_counter, show: Callable[[Path], None] = open_image) -> dict:
    """Runs one receipt and returns the CSV row (without participant/timestamp)."""
    show(TURKISH / gold["image"])
    start = clock()
    values, changed, chars = {}, 0, 0
    for field in FIELDS:
        if mode == "manual":
            typed = ask(f"  {field}: ")
            chars += len(typed.strip())
            values[field] = normalize_entry(field, typed)
        else:
            shown = (pred or {}).get(field)
            typed = ask(f"  {field} = {shown!r}  (Enter = correct, or type the right value): ")
            if typed.strip():
                changed += 1
                chars += len(typed.strip())
                values[field] = normalize_entry(field, typed)
            else:
                values[field] = shown
    seconds = clock() - start
    ok = compare_receipt(gold, values)
    return {
        "mode": mode, "id": gold["id"], "seconds": round(seconds, 2), **values,
        "fields_changed": changed if mode == "review" else "", "chars_typed": chars,
        **{f"{f}_correct": int(ok[f]) for f in FIELDS}, "all_correct": int(all(ok.values())),
    }


def done_ids(path: Path, participant: str, mode: str) -> set[str]:
    if not path.exists():
        return set()
    with open(path, encoding="utf-8") as f:
        return {r["id"] for r in csv.DictReader(f) if r["participant"] == participant and r["mode"] == mode}


def append_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_HEADER)
        if new:
            w.writeheader()
        w.writerow(row)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", required=True, choices=["manual", "review"])
    ap.add_argument("--participant", required=True, help="member number or initials (no full names)")
    ap.add_argument("--resume", action="store_true", help="skip receipts this participant already did")
    ap.add_argument("--out", type=Path, default=TIMING_CSV)
    args = ap.parse_args(argv)

    receipts = assign_groups(test_receipts())[args.mode]
    preds = {r["id"]: r for r in read_jsonl(REVIEW_SOURCE)} if args.mode == "review" else {}
    skip = done_ids(args.out, args.participant, args.mode)
    if skip and not args.resume:
        sys.exit(f"Participant {args.participant} already has {args.mode} rows in {args.out}. "
                 "Use --resume to continue, or another --participant.")
    todo = [g for g in receipts if g["id"] not in skip]

    print(f"Task: {args.mode}, {len(todo)} receipts. Type q and Enter at the start prompt to stop.\n")
    for i, gold in enumerate(todo, 1):
        if input(f"[{i}/{len(todo)}] {gold['id']}: press Enter to open the photo and start the timer ")\
                .strip().lower() == "q":
            break
        row = timed_task(args.mode, gold, preds.get(gold["id"]))
        row.update(participant=args.participant, timestamp=dt.datetime.now().isoformat(timespec="seconds"))
        append_row(args.out, row)
        print(f"  saved: {row['seconds']} s, all 4 fields correct: {'yes' if row['all_correct'] else 'no'}\n")
    print(f"Rows are in {args.out}. Next: python -m benchmark.gain")


if __name__ == "__main__":
    main()

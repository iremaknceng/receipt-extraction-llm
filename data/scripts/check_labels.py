"""Sanity checks on the generated SROIE labels.

prepare_sroie.py only reports rows it could not convert. This script looks for
labels that converted fine but look suspicious, so they can be checked against
the photo by hand. It does not change any label.

Usage (from the project folder, after prepare_sroie.py):
    python data/scripts/check_labels.py
Output:
    data/sroie/sanity_report.csv
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent  # the data/ folder
LABELS = DATA / "sroie" / "labels.jsonl"
REPORT = DATA / "sroie" / "sanity_report.csv"


def checks(r):
    found = []
    total = float(r["total"]) if r["total"] else None
    if total is not None and total <= 0:
        found.append(f"total is zero or negative ({r['total']})")
    if total is not None and total > 5000:
        found.append(f"very large total ({r['total']})")
    if r["date"] and not ("2015" <= r["date"][:4] <= "2019"):
        found.append(f"date outside 2015-2019 ({r['date']})")
    if len(r["company"]) < 4:
        found.append(f"very short company ({r['company']!r})")
    if len(r["address"]) < 15:
        found.append(f"very short address ({r['address']!r})")
    if re.search(r"\b[A-Z]\d{4}\b", r["address"]):
        found.append("letter+4 digits in address, possible OCR error in postcode (e.g. B1750)")
    if not re.search(r"\b\d{5}\b", r["address"]):
        found.append("no 5-digit postcode in address")
    if re.search(r"(TEL|FAX|GST|ROC|@|WWW)", r["address"], re.I):
        found.append("address contains phone/tax/web text")
    return found


def main():
    rows = [json.loads(line) for line in open(LABELS, encoding="utf-8")]
    out = []
    for r in rows:
        for issue in checks(r):
            out.append([r["id"], issue])
    dup = Counter((r["company"], r["date"], r["total"]) for r in rows)
    for r in rows:
        if dup[(r["company"], r["date"], r["total"])] > 1:
            out.append([r["id"], "same company, date and total as another receipt (possible duplicate)"])

    with open(REPORT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["id", "warning"])
        w.writerows(sorted(out))

    print(f"Receipts checked : {len(rows)}")
    print(f"Warnings         : {len(out)} on {len({o[0] for o in out})} receipts -> data/sroie/sanity_report.csv")
    for issue, n in Counter(re.sub(r" \(.*\)$", "", o[1]) for o in out).most_common():
        print(f"  {n:4d}  {issue}")


if __name__ == "__main__":
    main()

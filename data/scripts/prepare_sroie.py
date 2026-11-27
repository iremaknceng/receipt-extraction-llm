"""Convert SROIE ground truth (entities/*.txt) to the project's common label format.

Labelling rules: data/etiketleme_kurallari.md
  - date  -> YYYY-MM-DD
  - total -> dot decimal, no thousands separator, 2 decimals (e.g. 1234.50); may be negative

Usage (from the repository root):
    python data/scripts/prepare_sroie.py
Input : data/raw/SROIE2019/test/entities/*.txt and .../test/img/*.jpg
Output: data/sroie/labels.jsonl  ground truth for the 347 test receipts
        data/sroie/issues.csv    rows that could not be converted or need a manual look
Manual corrections in data/sroie/corrections.json are applied, each with its reason.
"""
import csv
import json
import random
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent  # the data/ folder
RAW = DATA / "raw" / "SROIE2019" / "test"
OUT = DATA / "sroie"
SUBSET_SIZE = 100  # fixed subset that every method is run on
SEED = 42

MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def normalize_date(s):
    """Return (YYYY-MM-DD, note), or (None, reason) if the date cannot be parsed."""
    if not s:
        return None, "empty date"
    t = s.strip().upper()
    t = re.sub(r"\s+\d{1,2}:\d{2}(:\d{2})?.*$", "", t)   # drop a trailing time
    note = ""

    def build(d, m, y):
        nonlocal note
        d, m, y = int(d), int(m), int(y)
        if y < 100:
            y += 2000
        if m > 12 and d <= 12:  # written as MM/DD
            d, m = m, d
            note = "day and month swapped (MM/DD on receipt)"
        if not (1 <= d <= 31 and 1 <= m <= 12 and 2000 <= y <= 2030):
            return None
        return f"{y:04d}-{m:02d}-{d:02d}"

    # 2018-01-15 / 2018/01/15
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", t)
    if m:
        return build(m[3], m[2], m[1]), note
    # 15/01/2018, 15-01-18, 15.01.2018, 15 01 2018
    m = re.fullmatch(r"(\d{1,2})\s*[-/. ]\s*(\d{1,2})\s*[-/. ]\s*(\d{2}|\d{4})", t)
    if m:
        return build(m[1], m[2], m[3]), note
    # 14/JUN/2017, 14-JUN-17, 14 JUN 2017, 14JUN2017
    m = re.fullmatch(r"(\d{1,2})\s*[-/. ]?\s*([A-Z]{3})[A-Z]*\s*[-/. ,]?\s*(\d{2}|\d{4})", t)
    if m and m[2] in MONTHS:
        return build(m[1], MONTHS[m[2]], m[3]), note
    # JUN 14, 2017 / JUN 14 2017
    m = re.fullmatch(r"([A-Z]{3})[A-Z]*\s*(\d{1,2})\s*,?\s*(\d{2}|\d{4})", t)
    if m and m[1] in MONTHS:
        return build(m[2], MONTHS[m[1]], m[3]), note
    return None, f"unknown date format: {s!r}"


def normalize_total(s):
    """Return (normalized total, note), e.g. 'RM 1,234.50' -> '1234.50'."""
    if not s:
        return None, "empty total"
    t = re.sub(r"(RM|MYR|\$|\s)", "", s.strip().upper())
    sign = ""
    if t.startswith("-"):  # adjustment notes / refunds have negative totals
        sign, t = "-", t[1:]
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", t):  # 1,234.50: comma as thousands separator
        t = t.replace(",", "")
    elif re.fullmatch(r"\d+,\d{1,2}", t):  # 12,50: comma as decimal separator
        t = t.replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None, f"unknown amount format: {s!r}"
    return f"{sign}{float(t):.2f}", ("negative total (adjustment note / refund)" if sign else "")


def read_entities(path):
    raw = path.read_bytes().decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def main():
    ent_dir, img_dir = RAW / "entities", RAW / "img"
    if not ent_dir.exists():
        sys.exit(f"Folder not found: {ent_dir}\nUnzip SROIE into data/raw/SROIE2019 first.")
    OUT.mkdir(parents=True, exist_ok=True)

    corr_path = OUT / "corrections.json"
    corrections = json.loads(corr_path.read_text(encoding="utf-8")) if corr_path.exists() else {}

    rows, problems = [], []
    for f in sorted(ent_dir.glob("*.txt")):
        rid = f.stem
        img = img_dir / f"{rid}.jpg"
        e = read_entities(f)
        if e is None:
            problems.append([rid, "dosya", "", "cannot parse JSON"])
            continue
        if not img.exists():
            problems.append([rid, "image", "", "image missing"])
            continue

        date, dnote = normalize_date(e.get("date", ""))
        total, tnote = normalize_total(e.get("total", ""))
        row = {
            "id": rid,
            "image": f"raw/SROIE2019/test/img/{rid}.jpg",  # relative to data/
            "company": (e.get("company") or "").strip(),
            "company_aliases": [],
            "address": (e.get("address") or "").strip(),
            "date": date,
            "total": total,
            "date_raw": e.get("date", ""),
            "total_raw": e.get("total", ""),
            "split": "test",
            "source": "SROIE2019",
            "notes": "",
        }
        if tnote.startswith("negative"):
            row["notes"] = tnote
            tnote = ""
        for field, note in (("date", dnote), ("total", tnote)):
            if note:
                problems.append([rid, field, e.get(field, ""), note])
        for field in ("company", "address"):
            if not row[field]:
                problems.append([rid, field, "", f"empty {field}"])

        # manual corrections, each with a documented reason
        for field, fix in corrections.get(rid, {}).items():
            row[field] = fix["value"]
            row["notes"] = (row["notes"] + "; " if row["notes"] else "") + f"corrected {field}: {fix['reason']}"
        rows.append(row)

    # fixed random subset shared by all methods
    ids = [r["id"] for r in rows]
    subset = set(random.Random(SEED).sample(ids, min(SUBSET_SIZE, len(ids))))
    for r in rows:
        r["subset100"] = r["id"] in subset

    with open(OUT / "labels.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT / "issues.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["id", "field", "raw_value", "issue"])
        w.writerows(problems)

    ok = sum(1 for r in rows if r["date"] and r["total"] and r["company"] and r["address"])
    print(f"Receipts read      : {len(rows)}")
    print(f"All 4 fields set   : {ok}")
    print(f"Need a manual look : {len(problems)} rows -> data/sroie/issues.csv")
    print(f"Corrections applied: {sum(1 for r in rows if 'corrected' in r['notes'])}")
    print(f"Subset size        : {SUBSET_SIZE} (seed={SEED})")


if __name__ == "__main__":
    main()

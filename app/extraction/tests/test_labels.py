import json
from pathlib import Path

import pytest

from app.extraction.schema import Receipt, parse_amount, parse_date

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
LABEL_FILES = [DATA_DIR / "sroie" / "labels.jsonl", DATA_DIR / "turkish" / "labels.jsonl"]
SCHEMA_FIELDS = {"company", "date", "address", "total"}
EXPECTED_KEYS = SCHEMA_FIELDS | {"id", "image", "company_aliases", "split"}


def load_rows(path):
    if not path.exists():
        pytest.skip(f"label file not found: {path}")
    rows = []
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if line.strip():
                rows.append((number, json.loads(line)))
    return rows


def row_problems(row):
    problems = []
    missing = EXPECTED_KEYS - row.keys()
    if missing:
        problems.append(f"missing keys {sorted(missing)}")
    if "merchant" in row:
        problems.append("uses 'merchant' instead of 'company'")
    try:
        receipt = Receipt.model_validate({name: row.get(name) for name in SCHEMA_FIELDS})
    except Exception as exc:
        return problems + [f"Receipt validation failed: {exc}"]
    if row.get("date") and (receipt.date is None or receipt.date.isoformat() != row["date"]):
        problems.append(f"date round-trip {row['date']!r} -> {receipt.date}")
    if row.get("total") not in (None, ""):
        if receipt.total is None or receipt.total != float(row["total"]):
            problems.append(f"total round-trip {row['total']!r} -> {receipt.total}")
    if row.get("date_raw"):
        parsed = parse_date(row["date_raw"])
        if parsed is None or parsed.isoformat() != row.get("date"):
            problems.append(f"date_raw {row['date_raw']!r} -> {parsed}, label {row.get('date')!r}")
    if row.get("total_raw"):
        parsed = parse_amount(row["total_raw"])
        if parsed is None or row.get("total") in (None, "") or parsed != float(row["total"]):
            problems.append(f"total_raw {row['total_raw']!r} -> {parsed}, label {row.get('total')!r}")
    return problems


@pytest.mark.parametrize("path", LABEL_FILES, ids=lambda p: p.parent.name)
def test_labels_round_trip_through_receipt(path):
    failures = []
    for number, row in load_rows(path):
        for problem in row_problems(row):
            failures.append(f"{path.parent.name} line {number} {row.get('id')}: {problem}")
    assert not failures, "\n".join(failures)

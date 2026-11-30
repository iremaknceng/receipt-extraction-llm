"""Ground-truth labels and example receipts for the UI. Owner: (7)

When the uploaded image is one of the labelled receipts in data/, the UI shows
the expected values next to the predictions. Matching uses the evaluation code
(evaluation/metrics.py), so a check mark here means the same as in the report.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

try:  # same normalisation as the backend (needs pydantic, which the backend installs)
    from app.extraction.schema import parse_amount, parse_date
except ImportError:  # pragma: no cover
    parse_amount = parse_date = None


def _load_jsonl(path: Path, source: str) -> dict[str, dict]:
    labels = {}
    if not path.exists():
        return labels
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            row["_source"] = source
            labels[Path(row["image"]).stem] = row
    return labels


def _load_samples() -> dict[str, dict]:
    """data/samples/*.json are raw SROIE labels (e.g. date 11/01/2018): normalise them."""
    labels = {}
    for path in sorted((DATA / "samples").glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if parse_date and row.get("date"):
            parsed = parse_date(row["date"])
            row["date"] = parsed.isoformat() if parsed else row["date"]
        if parse_amount and row.get("total") not in (None, ""):
            row["total"] = parse_amount(row["total"])
        row.update(id=path.stem, company_aliases=[], split="dev", _source="data/samples")
        labels[path.stem] = row
    return labels


LABELS: dict[str, dict] = {
    **_load_jsonl(DATA / "sroie" / "labels.jsonl", "data/sroie/labels.jsonl"),
    **_load_samples(),
    **_load_jsonl(DATA / "turkish" / "labels.jsonl", "data/turkish/labels.jsonl"),
}


def lookup(image_path: Optional[str]) -> Optional[dict]:
    """Label for an image, matched by file name without extension (TR014.jpg -> TR014)."""
    if not image_path:
        return None
    return LABELS.get(Path(image_path).stem)


_ORDER = {"trap": 0, "hard": 1, "normal": 2}


def examples() -> list[str]:
    """Image paths for the example gallery: Turkish trap and hard cases first, then SROIE samples."""
    turkish = sorted(
        (row for row in LABELS.values() if row["_source"].startswith("data/turkish")),
        key=lambda r: (_ORDER.get(r.get("difficulty"), 9), r["id"]),
    )
    paths = [DATA / "turkish" / r["image"] for r in turkish]
    paths += sorted((DATA / "samples").glob("*.jpg"))
    return [str(p) for p in paths if p.exists()]


def caption(image_path: str) -> Optional[str]:
    """Label under an example thumbnail: 'Hard' or 'Trap' for difficult receipts, otherwise none."""
    difficulty = (lookup(image_path) or {}).get("difficulty")
    return {"hard": "Hard", "trap": "Trap"}.get(difficulty)

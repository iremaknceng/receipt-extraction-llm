# Benchmark – Owner: (8) Zuhal Çolak

Latency and cost per receipt for both pipelines, plus manual-entry time vs. automatic time (gain calculation).
Standard library only (plus `evaluation/metrics.py`); no API key and no network needed.

## Files

| File | What it does |
|---|---|
| `latency_cost.py` | Latency (mean, median, p90, min–max, OCR stage vs LLM stage), tokens and API cost per receipt, from the measured prediction files in `evaluation/predictions/` |
| `manual_entry.py` | Stopwatch for a person: manual entry of the 4 fields, or checking the VLM result (Turkish test receipts) |
| `gain.py` | Combines the stopwatch times with the measured latency, cost and accuracy: time saved, hours per 1,000 receipts, cost per 1,000 receipts, characters typed |
| `common.py` | Shared helpers and the Gemini price (source and date in the file) |
| `tests/` | `python -m pytest benchmark` |
| `results/` | Generated tables: `latency_cost.md/.csv`, `manual_timing.csv`, `gain.md` |

## Usage (from the repository root)

```bash
# 1. Latency and cost (works now, uses the evaluation runs)
python -m benchmark.latency_cost

# 2. Stopwatch, about 15 minutes. --participant = member number or initials, never a full name
python -m benchmark.manual_entry --mode manual --participant 8   # 10 receipts: type the 4 fields
python -m benchmark.manual_entry --mode review --participant 8   # 7 other receipts: check the VLM result

# 3. Gain table for the report (heading 6)
python -m benchmark.gain
```

Stopwatch rules: the timer starts when you press Enter (the photo opens) and stops when you confirm the last field.
Type the values as you would in a form (date as on the receipt, e.g. `06.11.2026`; total as on the receipt, e.g. `850,00`).
Do not look at the receipts before the run, and do the run only once per participant; add `--resume` after a break.

## Definitions

- **Latency** = `latency_s` of each receipt: the whole pipeline call, retries included. OCR+LLM = EasyOCR on the local
  computer (`ocr_latency_s`) + Gemini API call; VLM = one Gemini API call.
- **Cost per receipt** = (input tokens × input price + output tokens × output price) / 1,000,000. Price of
  `gemini-3.5-flash-lite`, Gemini API paid tier: $0.30 / $2.50 per 1M input / output tokens
  (https://ai.google.dev/gemini-api/docs/pricing, checked 2026-11-30). The team used the free tier ($0).
- **Time saved** = manual time − (VLM latency + review time). Hours per 1,000 receipts = saved s × 1,000 / 3,600.
- Accuracy of typed / reviewed values uses the same rules as `evaluation/metrics.py`.
- Manual and review tasks use different receipts (17 Turkish test receipts shuffled with seed 42: 10 manual, 7 review).

Every number in these tables comes from a run; nothing is estimated. See `docs/gain_and_value.md` for the report text.

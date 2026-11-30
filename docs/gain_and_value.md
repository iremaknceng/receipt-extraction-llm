# 6. Gain and Value

Report heading 6 (assignment R7). Written by Zuhal Çolak (8). Every number comes from the team's own runs:
latency and tokens from `evaluation/predictions/` (via `python -m benchmark.latency_cost`), human times from the stopwatch
`python -m benchmark.manual_entry` (via `python -m benchmark.gain`). Generated tables: `benchmark/results/latency_cost.md`, `benchmark/results/gain.md`.

> **Before submission:** the values marked ⟨…⟩ come from the stopwatch run. Copy them from
> `benchmark/results/gain.md` after running the two stopwatch commands in `benchmark/README.md`. Do not estimate them.

## 6.1 Who gains what

Our target user is a person or small business who keeps track of paper receipts (expense reports, bookkeeping, personal
budget) and today types the store, address, date and total of each receipt into a form or a spreadsheet by hand.
The application replaces typing with checking: the user uploads a photo, the fields come back as JSON in about 2 seconds,
and the user only confirms or corrects them.

## 6.2 Speed and cost of the application (measured)

| Measured on | Method | Mean latency per receipt | Median | API cost per receipt | API cost per 1,000 receipts |
|---|---|---|---|---|---|
| SROIE, 100 receipts | OCR+LLM | 5.47 s | 4.31 s | $0.00049 | $0.49 |
| SROIE, 100 receipts | VLM | 2.64 s | 2.37 s | $0.00070 | $0.70 |
| Turkish, 17 receipts | OCR+LLM | 4.53 s | 4.17 s | $0.00050 | $0.50 |
| Turkish, 17 receipts | VLM | 2.02 s | 1.45 s | $0.00074 | $0.74 |

Source: `benchmark/results/latency_cost.md`. Model `gemini-3.5-flash-lite` in both pipelines.

- **The VLM is about 2× faster than OCR+LLM** (2.64 s vs 5.47 s on SROIE; 2.02 s vs 4.53 s on Turkish receipts).
  Most of the OCR+LLM time is the local EasyOCR step: 4.43 s of 5.47 s on SROIE, the Gemini call takes 1.04 s.
- **The VLM costs about 1.4× more per receipt** (1,571 vs 855 input tokens on SROIE, because the image is sent instead of
  text), but both stay below one tenth of a US cent per receipt: under $1 per 1,000 receipts.
- **The VLM is also more accurate** (all 4 fields correct: 87/100 vs 59/100 on SROIE, 13/17 vs 6/17 on Turkish receipts;
  `evaluation/results/`). So the extra $0.21 per 1,000 receipts buys both speed and accuracy. This is why the VLM is the
  method we recommend to the user.

How the cost is calculated: cost per receipt = (input tokens × $0.30 + output tokens × $2.50) / 1,000,000, using the
token counts the Gemini API returned for every receipt and the paid-tier price of `gemini-3.5-flash-lite`
(Gemini API pricing page, checked 2026-11-30, reference [11]). Our own runs used the free tier and cost $0; the paid
price shows what a real deployment would pay. EasyOCR runs on the user's computer and has no API cost.

## 6.3 Time saved for the user (stopwatch)

A team member timed two tasks on the Turkish test receipts (photos with personal data masked):

- **A. Manual entry** – read the photo and type the 4 fields (10 receipts).
- **B. VLM + check** – see the VLM result for the receipt, check it against the photo, correct a field only if it is wrong
  (the other 7 receipts, so the receipt is not already known from task A).

| Workflow (per receipt) | Time | Saved vs manual | Hours saved per 1,000 receipts | API cost per 1,000 receipts | All 4 fields correct |
|---|---|---|---|---|---|
| A. Manual entry (today) | ⟨A⟩ s | – | – | $0 | ⟨A acc⟩ |
| B. VLM + human check (recommended) | ⟨B⟩ s | ⟨A−B⟩ s (⟨%⟩) | ⟨h⟩ h | $0.74 | ⟨B acc⟩ |
| C. VLM only, no check | 2.0 s | ⟨A−C⟩ s | ⟨h⟩ h | $0.74 | 13/17 (76%) |
| D. OCR+LLM only, no check | 4.5 s | ⟨A−D⟩ s | ⟨h⟩ h | $0.50 | 6/17 (35%) |

Source: `benchmark/results/gain.md` (copy the full table from there).

How each figure is calculated (the same text is printed under the generated table):
- Time A = mean stopwatch time for manual entry, from opening the photo to confirming the last field.
- Time B = mean VLM latency (2.02 s) + mean stopwatch time for checking and correcting the VLM result.
- Saved = Time A − time of the workflow; saved % = saved / Time A × 100.
- Hours saved per 1,000 receipts = saved seconds × 1,000 / 3,600.
- "All 4 fields correct" is scored with the same rules as the evaluation (`evaluation/metrics.py`), on the values the
  person finally entered (A, B) or on the pipeline output (C, D).
- Manual steps removed: in A the person types every character of the 4 fields (⟨chars A⟩ characters per receipt on
  average); in B only the corrections (⟨chars B⟩ characters per receipt).

**Why we recommend B and not C.** Without a check, the VLM leaves at least one wrong field on 4 of 17 Turkish receipts
(24%). For bookkeeping a wrong total or date is not acceptable, so the user should keep a short check. B keeps the
accuracy of a person but removes the typing.

## 6.4 Summary for the user

- About 2 seconds and less than $0.001 per receipt for the extraction itself.
- ⟨A−B⟩ seconds saved per receipt with a human check, ⟨h⟩ hours per 1,000 receipts.
- The user types ⟨chars B⟩ instead of ⟨chars A⟩ characters per receipt.

Limitations of these figures: the stopwatch groups are small (10 and 7 receipts) and were timed by one team member, so
the time figures are an estimate for these receipts, not a general law. The latency depends on the network and on the
computer that runs EasyOCR (pipeline A); all latency figures come from the same evaluation runs.

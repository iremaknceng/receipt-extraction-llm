# Presentation and video – part of Zuhal Çolak (8)

Content for the slides and the video narration that member 8 presents: literature, gain and value, AI usage.
All numbers are from `evaluation/results/`, `benchmark/results/` and `docs/ai_usage.md`.

## Slide: Literature (8 verified sources)

Title: **What the literature says**

| Step | Source | Lesson for us |
|---|---|---|
| Benchmark | SROIE – Huang et al., ICDAR 2019 | Our test set and our 4 fields |
| OCR | CRAFT – Baek et al., CVPR 2019 | Text detector inside EasyOCR |
| OCR + layout model | LayoutLM – Xu et al., KDD 2020 | Accurate, but needs training data per document type |
| OCR-free | Donut – Kim et al., ECCV 2022 | OCR errors propagate → read the image directly |
| LLM on OCR text | LMDX – Perot et al., 2023 | LLMs lose layout → address field is hard |
| Multimodal LLMs | OCRBench – Liu et al., 2023 | Weaker on multilingual text → test on Turkish too |
| Models | Gemini (2023), Qwen2-VL (2024) | Commercial API vs. open-weight VLM |

Footer: "All 8 checked on arXiv – links in the report, References."

## Slide: Gain and value

Title: **What the user gains**

- Extraction in **2.0 s** per receipt (VLM, Turkish receipts), **2× faster** than OCR+LLM (4.5 s).
- **$0.74 per 1,000 receipts** (Gemini paid-tier price; OCR+LLM $0.50).
- Manual entry **85 s** → app + check **28 s**: **57 s saved per receipt (67%)**, **about 16 hours per 1,000 receipts**.
- Typing **101 → 0 characters** per receipt.
- But: the check caught **0 of 4** VLM errors → check date and total carefully.
- Small print: "Stopwatch on 17 Turkish test receipts (10 manual, 7 check); latency from our evaluation runs;
  calculation in the report, heading 6."

## Slide: AI usage

Title: **Where we used AI – and how we checked it**

| Tool | Used for | Checked by |
|---|---|---|
| Claude / Claude Code | First versions of pipeline code, tests, UI, data scripts, benchmark scripts | Unit tests (all pass), runs on real receipts, line-by-line review by the owner |
| Claude | Labelling-rule and ground-truth drafts | Every label compared with its photo by hand |
| Claude | Literature search, report drafts | Every paper opened on arXiv; every number re-run from our scripts |

Footer: "Full table, one row per use: report heading 9 / `docs/ai_usage.md`. No number and no reference was taken from an AI answer."

(Update the rows if teammates add new kinds of use to `docs/ai_usage.md` before the presentation.)

## Video narration

**0:15–0:30 – Literature and alternatives** (about 40 words)

> "Earlier work either reads the receipt with OCR and then extracts the fields, like LayoutLM and LMDX, or reads the
> image directly, like Donut. We compare both: OCR plus an LLM, and a vision-language model. Fine-tuning LayoutLM was
> our third option, but it needs far more labelled data."

**1:40–2:00 – Gain and value and conclusion** (about 60 words)

> "The vision model returns a receipt in two seconds for less than one tenth of a cent, and gets all four fields right on
> 87 of 100 SROIE receipts. Checking its answer takes 28 seconds instead of 85 seconds of typing: about 16 hours saved
> per thousand receipts. But our check missed all four wrong fields, so the user must check date and total carefully."

Check before recording: Alternative Methods (heading 3) is written by members 2 and 3; keep the 0:15–0:30 sentence in
line with their final table.

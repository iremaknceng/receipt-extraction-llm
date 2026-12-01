# Presentation – part of Furkan Canik (2)

Content for the slide that member 2 presents: the OCR + LLM alternative (pipeline A).
All numbers are from `evaluation/results/` and `benchmark/results/latency_cost.md`. Details: [`ocr_pipeline_furkan.md`](ocr_pipeline_furkan.md).
Member 2 has no part in the 2-minute video (see the team plan); the video narration below is optional, for use if the team wants it.

## Slide: Pipeline A – OCR + LLM

Title: **Pipeline A: read the text first, then let the LLM find the fields**

Flow (left to right): `Photo → OpenCV preprocessing → EasyOCR (local CPU) → text → Gemini (text only) → JSON`

- **Preprocessing:** grayscale, upscale to ≥ 1,000 px, CLAHE contrast, light denoising, deskew (0.5°–15°).
- **OCR:** EasyOCR, English + Turkish, CPU only; chosen over Tesseract (made for flat scans) and PaddleOCR (needs a second framework).
- **Our additions:** boxes sorted into receipt lines, so `TOPLAM` stays next to `364.00`; small fixes such as `15 .00` → `15.00`.
- **Result:** mean field accuracy **83.2%** on SROIE (VLM 96.5%) and **76.5%** on Turkish receipts (VLM 94.1%).
- **Why:** OCR mistakes reach the LLM, which cannot see the image. We re-ran OCR on 4 Turkish receipts: all 8 of their wrong fields are already wrong in the OCR text – 6 misread characters (e.g. blurry TR019: `Takih 26/10/2020` instead of 2026), 2 from two lines merged by our line ordering.
- **Speed:** 5.5 s per receipt, about **80% of it the local OCR step**; cost $0.49 per 1,000 receipts (VLM $0.71).

Small print: "SROIE: 100 receipts; Turkish: 17 test receipts; gemini-3.5-flash-lite for both pipelines. Error causes checked by re-running OCR on TR019, TR016, TR010, TR002 (8 of 16 wrong fields)."

## Speaker notes (about 55 seconds)

> "Pipeline A works in two steps. First we clean up the photo with OpenCV – contrast, noise, and a small tilt – and
> read it with EasyOCR on the laptop's CPU. We chose EasyOCR because it handles tilted, crumpled photos, reads Turkish,
> and installs with one command. EasyOCR gives loose boxes, so we sort them into receipt lines and fix small errors like
> a space inside a price. Then Gemini reads only this text and returns the four fields.
> The weak point is that every OCR mistake reaches the LLM, and the LLM cannot look at the image. When we re-ran OCR on
> four Turkish receipts, every wrong answer we checked was already wrong in the OCR text, like a year read as 2020. On SROIE this pipeline
> got 83 percent of the fields right, against 97 percent for the vision model, and most errors were in long company
> names and addresses. It is cheaper per call, but slower, because about 80 percent of its time is local OCR."

## Optional video line (about 20 words, only if the team gives this part a slot)

> "Pipeline A reads the receipt with EasyOCR first, then Gemini finds the fields in the text – cheaper, but OCR errors carry through."

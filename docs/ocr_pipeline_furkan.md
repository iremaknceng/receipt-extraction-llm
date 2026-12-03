# 3. Alternative Methods (OCR part) and 5. Implementation (OCR part)

Report headings 3 and 5, OCR part (assignment R5, R6). Written by Furkan Canik (2), owner of `app/ocr_pipeline/`.
The VLM part of heading 3 is written by member 3. The LLM step of pipeline A (prompt, Gemini call, retry) belongs to
member 4 and is only referred to here. Every number below comes from the team's own files:
`evaluation/results/`, `evaluation/predictions/` and `benchmark/results/latency_cost.md`.

---

## 3.x Alternatives for reading the receipt (pipeline A)

Pipeline A splits the task in two: an OCR engine turns the photo into plain text, and a text-only LLM (Gemini) finds
the fields in that text. For the first step we had to choose an OCR engine. We looked at the three open-source engines
named in the project plan.

| | Tesseract | EasyOCR (chosen) | PaddleOCR |
|---|---|---|---|
| What it is | Classic OCR engine; since version 4 its recognizer is an LSTM network that reads text line by line | Deep-learning OCR in PyTorch: CRAFT finds the text regions [2], a CRNN reads them [10] | Deep-learning OCR toolkit by Baidu, built on its own framework PaddlePaddle |
| Turkish | Yes (language data file) | Yes (`tr`) | Yes, in its multilingual Latin-script models |
| Installation on our computers | Python package plus a separate program (e.g. `brew install tesseract`) and language files | One command: `pip install easyocr` | `pip install paddlepaddle paddleocr`: a second deep-learning framework next to PyTorch |
| Typical strength | Clean, flat, scanned pages | Photos with tilted or uneven text (CRAFT detects text character by character) | Strong accuracy and extra layout tools |
| Runs on CPU, no API cost | Yes | Yes | Yes |

**Why EasyOCR.** Our receipts are phone photos: crumpled, folded, tilted, with shadows (see the "hard" receipts in
`data/turkish/labels.jsonl`). CRAFT, the detector inside EasyOCR, was made for curved and deformed text [2], which
matches this case better than an engine tuned for flat scans. EasyOCR reads Turkish, runs on the CPU of a normal laptop
and installs with one `pip` command on Windows and macOS, so every team member could run pipeline A without extra
setup. PaddleOCR would have added a second deep-learning framework to the project for the same job.

**What we did not do.** We did not run Tesseract or PaddleOCR on our test sets, so the table above compares the engines
by their documentation and our setup needs, not by measured accuracy. A head-to-head OCR test on the 17 Turkish test
receipts is the obvious next step (see Limitations).

**OCR + LLM compared with the VLM, as measured.** Keeping OCR as a separate step has two practical advantages and one
large cost:

- It is cheaper per call: the LLM receives text, not an image. Mean input tokens per receipt are 855 for OCR+LLM and
  1,571 for the VLM on SROIE (`benchmark/results/latency_cost.md`), and EasyOCR itself has no API cost.
- The OCR text can be shown to the user and checked, which the UI does (`ocr_text` in `run_ocr_pipeline_detailed`).
- But every OCR mistake reaches the LLM, which cannot see the image to correct it. On our test sets OCR+LLM was clearly
  less accurate: mean field accuracy 83.2% vs 96.5% for the VLM on SROIE (100 receipts) and 76.5% vs 94.1% on the
  Turkish test set (17 receipts) (`evaluation/results/*/results_table.md`). It was also slower (5.47 s vs 2.64 s per
  SROIE receipt), and most of that time is the OCR step (see 5.4.6).

This is the trade-off described in the literature: OCR errors propagate to the extraction step, which is the reason
OCR-free models such as Donut were proposed [4].

---

## 5.4 Implementation of the OCR step

Code: `app/ocr_pipeline/pipeline.py`. The OCR step takes the image as bytes (as uploaded through the API) and returns
plain text, one receipt line per text line. Libraries: OpenCV and NumPy for the image, EasyOCR for reading.

### 5.4.1 Preprocessing (`on_isle`)

| Step | What the code does | Why |
|---|---|---|
| Decode | `cv2.imdecode` on the uploaded bytes; a clear error if the file cannot be read (e.g. HEIC from an iPhone) | The API receives bytes, not a file path |
| Grayscale | `cv2.cvtColor(..., COLOR_BGR2GRAY)` | Colour does not help reading receipt text |
| Upscale | If the image is narrower than 1,000 px, scale it up to 1,000 px width (cubic interpolation) | Small receipt print is hard to read at low resolution |
| Contrast | CLAHE, clip limit 2.0, 8×8 tiles | Faded thermal print and uneven light (shadows) |
| Denoise | `cv2.fastNlMeansDenoising`, strength `h=5` (kept light) | Removes paper texture and camera noise without blurring the characters |
| Deskew (`egiklik_duzelt`) | Otsu threshold → coordinates of the dark (text) pixels → angle of their minimum-area rectangle, normalised to −45°…45°. The image is rotated only if the angle is between 0.5° and 15° | Slightly tilted photos; large angles are left alone because the estimate is not reliable there |

### 5.4.2 Reading the text (`ocr_text`)

- EasyOCR `Reader(["en", "tr"], gpu=False)`: English and Turkish, CPU only, so it runs on every team member's laptop.
  The reader is created once, on first use, and then reused; EasyOCR is imported only at that moment, so the API starts
  even on a computer where EasyOCR is not installed yet.
- `readtext(..., detail=1)` returns every detected text box with its corner points.

### 5.4.3 Line ordering and cleanup

**Line ordering (`satirlara_diz`).** EasyOCR returns boxes, not lines, and not in reading order. The code takes the
vertical centre and height of each box, sorts the boxes top to bottom, starts a new line when the next box is lower by
more than 0.6 × its height, and sorts each line left to right. A receipt line such as `TOPLAM 364.00` therefore stays
one line, with the label next to its amount, which is what the LLM needs to match labels and values.

**Cleanup (`temizle`).** Four small rules for errors we saw in the OCR output:

| Rule | Example (before → after) |
|---|---|
| Remove spaces inside numbers | `15 .00` → `15.00`, `400 . 00` → `400.00` |
| Letter o/O inside a number-like word → 0 | `0oo` → `000` |
| I or l before a unit → 1 | `SUT IL` → `SUT 1L` |
| Collapse repeated spaces | `TOPLAM  364.00` → `TOPLAM 364.00` |

### 5.4.4 Interface to the rest of the system

| Function | Returns | Used by |
|---|---|---|
| `ocr_text(image_bytes)` | Plain OCR text | `run_ocr_pipeline_detailed`; command-line test `python -m app.ocr_pipeline.pipeline <image>` |
| `run_ocr_pipeline_detailed(image_bytes, llm=None, question=None)` | `receipt`, `ocr_text`, `attempts`, `error`, `model`, `latency_s`, `ocr_latency_s`, tokens | Backend `app/main.py` (`/extract/ocr` and `/extract/compare`, which the UI (7) calls) and evaluation `evaluation/run_predictions.py`, whose prediction files the benchmark (8) uses |
| `run_ocr_pipeline(image_bytes, llm=None, question=None)` | `Receipt` | Short form: calls `run_ocr_pipeline_detailed` and returns only the receipt. Not called by the backend or the evaluation; covered by the unit tests in `app/extraction/tests/test_ocr_pipeline_llm.py` |

`run_ocr_pipeline_detailed` and the `question` parameter were added at the request of the UI developer (7). The Gemini
client, the timing and the token counts inside these two functions were added by member 4.

### 5.4.5 Problems found during development

1. **Skew correction turned the receipt sideways.** The first version read a 2° tilt as −88°, because the pixel
   coordinates were passed to OpenCV in (row, column) order and the angle was not normalised. The test receipt was then
   rotated almost 90°, and the OCR output was a list of scattered fragments. Fix: (x, y) order, angle normalised to
   −45°…45°, and no rotation above 15°. After the fix the same receipt was read line by line with the correct total.
   The first version also asked EasyOCR to try 90°/180°/270° rotations; this was removed together with the bug.
2. **SSL error on macOS** when EasyOCR downloaded its models the first time (Python from python.org has no certificate
   bundle by default). Fixed by running Python's `Install Certificates.command`; no code change.

These were found on a synthetic test receipt with known contents (not part of any test set).

### 5.4.6 What the measurements say about the OCR step

**Speed.** On the CPU of a laptop, the OCR step takes most of the time of pipeline A
(`benchmark/results/latency_cost.md`, `ocr_latency_s` in `evaluation/predictions/`):

| Test set | OCR step, mean | Whole OCR+LLM, mean | OCR share |
|---|---|---|---|
| SROIE (100) | 4.43 s | 5.47 s | 81% |
| Turkish test (17) | 3.59 s | 4.53 s | 79% |

So pipeline A is slower than the VLM (2.64 s and 2.02 s) mainly because of local OCR on the CPU (`gpu=False`), not
because of the LLM call.

**Where the errors come from (Turkish test set).** OCR+LLM got 16 fields wrong on 11 of the 17 receipts
(`evaluation/results/turkish-test/errors.md`). The prediction files do not keep the OCR text, so we first sorted the
errors by looking at the wrong values:

| Likely cause | Wrong fields | Examples |
|---|---|---|
| OCR misread letters or digits | 11 | TR019 (blurry): company `ShaYa Kahve San VE Tic A.$`, date `2020-10-26` instead of `2026-10-26`; TR016 (low resolution): month `06` instead of `08`; TR010: total `4275.0` instead of `275.00` |
| Text from a neighbouring line mixed in (reading order) | 3 | TR002: `TİC . MAH . LİMİTED ŞİRKETİ` ends up in the address and `MERKEZ` in the company |
| Field missing or only partly given | 2 | TR012: company empty; TR007: brand name missing from the company |

Then we checked this on real receipts (5.4.7).

### 5.4.7 Check on real receipts

On 2026-12-01 Furkan ran the OCR step of the repository code on his Mac (CPU) for the four Turkish test receipts with
the most instructive errors: `python -m app.ocr_pipeline.pipeline data/turkish/images/<id>.jpg`. This prints the OCR
text that pipeline A sends to the LLM. We compared it with the receipt photos and with `errors.md`. These four receipts
hold 8 of the 16 wrong fields. All 8 are explained by the OCR text:

| Receipt | Wrong field (got → expected) | What the OCR text says | Where the error starts |
|---|---|---|---|
| TR019 | date `2020-10-26` → `2026-10-26` | `Takih 26/10/2020` | OCR (last digit 6 read as 0) |
| TR019 | company `ShaYa Kahve San VE Tic A.$` → `STARBUCKS COFFEE SHAYA KAHVE SAN VE TİC. A.Ş.` | `STARBUCKS COFFEE` / `ShaYa Kahve San VE Tic A.$` | OCR (Ş read as $), **and** the LLM left out the first line, which OCR had read correctly |
| TR019 | address | `KETERBURGAz KAHvEALTI IEVK İİ` / `GÖK TÜPK KöYüj iST CD No: 12` / `... EYÜP/HST` | OCR (many letters wrong) |
| TR016 | date `2026-06-10` → `2026-08-10` | `Duzenlece Tarihi: 10.06.2026` | OCR (the receipt prints `10.08.2026`; 8 read as 6); the whole receipt is read poorly (photo only 346 px wide) |
| TR010 | total `4275.0` → `275.00` | `TOPLAM 4275,00`, but `'275,00` twice on other lines | OCR (the receipt prints `*275,00`; the `*` read as `4`), **and** the LLM did not compare it with the other two lines |
| TR010 | address | `CEVİZL tK Vh Vok Suvbul SK` / `No; 24/B BaktRkoY/tSTAHBUL` | OCR (many letters wrong) |
| TR002 | company and address | `CEF LEAP GIDA SANAYİ VE` / `MERKEZ TİC . MAH . LİMİTED ŞİRKETİ EYÜP SULTAN CAD NO` | **Our line ordering**: the printed lines `TİC. LİMİTED ŞİRKETİ` and `MERKEZ MAH. EYÜP SULTAN CAD. NO` sit very close and were joined into one line, so company and address words got mixed |

What this shows:

- The OCR step is the main source of errors: all 8 wrong values can already be seen in the OCR text. In 6 fields EasyOCR
  misread characters; in 2 fields (TR002) our line ordering mixed two lines.
- In 2 of the 8 fields (TR019 company, TR010 total) the LLM could also have done better with the same text.
- The TR002 error comes from our own line ordering (`satirlara_diz`, threshold 0.6 × box height), not from EasyOCR.
  The same joining happened twice on TR019 (`White` + `Chocolate Mocha Venti`, `TOPKDV` + `TOPLAM`), there without a
  wrong field: the total was still read as 265,00.
  A smaller threshold would separate such lines, but could also split one slightly tilted line into two. We did not
  change the code after the evaluation, so the measured results stay valid for the submitted code.
- The cleanup rules did not catch every case: `*850 ,@ 00` (TR002) and `TOPKDV 25 00` (TR010) still contain stray
  characters. The totals of these receipts were still extracted correctly, except TR010.

### 5.4.8 Limitations of the OCR step

- No measured comparison with Tesseract or PaddleOCR (see 3.x).
- The cleanup rules were written from the synthetic test receipt; on real receipts some stray characters remain (5.4.7),
  and the rules could also change text that was read correctly (for example a word made only of the letter O and digits).
- Line ordering can join two printed lines that sit close together (TR002 and TR019, 5.4.7).
- The OCR text is not stored with the predictions; we checked the error causes on 4 receipts (8 of 16 wrong fields)
  by running the OCR step again, not on all of them.
- CPU only; a GPU would shorten the OCR step but not every user has one.

References used here (numbers as in [`references.md`](references.md)): [2] CRAFT, [4] Donut, [10] EasyOCR.

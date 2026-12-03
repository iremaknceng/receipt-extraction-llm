# UI – Owner: (7) Hümeyra Koçtemiz

Gradio interface: upload a receipt, ask a question, and see the OCR+LLM and VLM results side by side.
The UI only talks to the backend over HTTP (`/extract/compare`, `/extract/ocr`, `/extract/vlm`).

## Run

From the repository root with the venv active:

```bash
python run.py        # backend (http://127.0.0.1:8000) + interface (http://127.0.0.1:7860)
```

This one command starts both and opens the interface in the browser; Ctrl+C stops both.
To work on the interface alone while the backend is already running: `python ui/app.py`.

Settings (optional, environment variables): `BACKEND_URL` (default `http://127.0.0.1:8000`),
`BACKEND_TIMEOUT_S` (default 300), `UI_PORT` (default 7860).

## Files

| File | What it does |
|---|---|
| `app.py` | Gradio layout and event handlers |
| `client.py` | HTTP calls to the backend; turns connection/HTTP failures into readable messages |
| `render.py` | HTML for the method cards and the comparison table (pure functions) |
| `ground_truth.py` | Loads labels from `data/` so labelled receipts show expected values; builds the example list |
| `style.css` | Styles for the HTML above (works in light and dark mode) |
| `tests/test_ui.py` | `pytest ui/tests` |

## What the screen shows

- Method cards: status (OK / partial / failed / empty), latency, answer + evidence for the question.
- Comparison table: both methods field by field, whether they agree, and — for labelled receipts in
  `data/` — the expected value with ✓/✗. ✓/✗ uses `evaluation/metrics.field_match`, the same rule as the report.
- Accordions: the OCR text (when the backend returns `ocr_text`) and the raw JSON response.

## Backend contract the UI expects

- `question` is sent as an optional form field.
- A pipeline block is the dict returned by `run_ocr_pipeline_detailed` / `run_vlm_pipeline_detailed`
  (`receipt`, `latency_s`, `attempts`, `error`, `ocr_text`, ...), or `{"error": "...", "latency_s"}` when
  the pipeline raised. The older `{"result": {...Receipt...}, "latency_s"}` shape is still understood.

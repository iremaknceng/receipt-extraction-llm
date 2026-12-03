# Technical Architecture

![Architecture diagram](architecture/architecture.png)

Vector version: [architecture/architecture.svg](architecture/architecture.svg). Source: [architecture/make_diagram.py](architecture/make_diagram.py).

## Request flow

`python run.py` starts both the FastAPI backend (127.0.0.1:8000) and the Gradio UI (127.0.0.1:7860) with one command and opens the UI in the browser; `python run.py --api-only` starts only the backend.

1. The user uploads a receipt photo (JPEG or PNG) in the Gradio UI and can add a question.
2. The UI sends the image and the question to the FastAPI backend over HTTP (`/extract/ocr`, `/extract/vlm` or `/extract/compare`, which runs both).
3. Pipeline A (OCR + LLM) prepares the image with OpenCV, reads the text with EasyOCR on the local CPU and sends the text with the prompt to Gemini.
4. Pipeline B (VLM) sends the image itself with the same prompt to Gemini.
5. In both pipelines, `app/extraction/retry.py` takes the model answer, finds the JSON in it and validates it with the `Receipt` schema. If the answer is invalid, the model is asked again with the error message (at most 3 model calls).
6. The backend returns the receipt fields and the run details (attempts, latency, tokens, error) to the UI, which shows both results side by side.

## Components

| Component | Code | What it does | Model / library | Runs on |
|---|---|---|---|---|
| User interface | `ui/app.py`, `ui/client.py` | Upload (file, clipboard, webcam), question, side-by-side results | Gradio | User's computer, 127.0.0.1:7860 |
| Backend API | `app/main.py` | Receives the image and question, calls the pipelines, returns JSON | FastAPI, Uvicorn | User's computer, 127.0.0.1:8000 |
| Preprocessing | `app/ocr_pipeline/pipeline.py` | Grayscale, upscaling to at least 1000 px width, CLAHE contrast, denoising, deskewing (up to 15°) | OpenCV | User's computer (CPU) |
| OCR | `app/ocr_pipeline/pipeline.py` | Finds and reads the text lines, sorts them top to bottom, fixes common OCR errors | EasyOCR, open-source (PyTorch), languages en + tr, `gpu=False`. Precision: not set in the code (library default) | User's computer (CPU) |
| VLM pipeline | `app/vlm_pipeline/pipeline.py` | Checks the image type, sends image + prompt to the model, counts tokens | Google Gemini API via `google-genai` | Request built locally, model runs in Google Cloud |
| Language / vision model | (external) | Reads the OCR text (pipeline A) or the image (pipeline B) and answers in JSON | `gemini-3.5-flash-lite`, commercial API (Google). Precision not disclosed by the provider. Temperature 0, 90 s timeout, up to 3 HTTP attempts on busy errors | Google Cloud |
| Prompts | `app/extraction/prompts.py` | One prompt for both pipelines: output schema, field rules, the user's question, an error hint on a retry | – | User's computer |
| LLM client | `app/extraction/llm_client.py` | Text call to Gemini for pipeline A, with the same client, model and settings as pipeline B; counts tokens | `google-genai` | User's computer (call), Google Cloud (model) |
| Validation and retry | `app/extraction/retry.py` | Finds the JSON in the answer, validates it, asks again with the error if it is invalid, keeps the valid fields after the last attempt | Pydantic | User's computer |
| Output schema | `app/extraction/schema.py` | `Receipt`: company, date (YYYY-MM-DD), address, total (number), answer, evidence; converts dates and amounts written in different formats | Pydantic | User's computer |
| Evaluation (offline) | `evaluation/` | Runs both pipelines on the test sets and compares the results with the labels | – | User's computer, run separately |

## Configuration

The API key (`GEMINI_API_KEY`) and the model (`VLM_MODEL`, one setting for both pipelines) are read from `.env`, which is not in the repository. Both pipelines use the same model and the same prompt, so their results can be compared fairly.

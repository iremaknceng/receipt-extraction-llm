"""FastAPI backend: joins the OCR+LLM and VLM pipelines in one API. Owner: (1)"""
import time

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile

from app.ocr_pipeline.pipeline import run_ocr_pipeline_detailed
from app.vlm_pipeline.pipeline import run_vlm_pipeline_detailed

load_dotenv()

app = FastAPI(title="Receipt Extraction with LLMs")


@app.get("/health")
def health():
    return {"status": "ok"}


def _timed(fn, image_bytes: bytes, question: str | None = None) -> dict:
    # fn is a *_detailed pipeline: it returns receipt, latency_s, attempts, error, ...
    # If it still raises, return the error so the other method's result is not lost.
    start = time.perf_counter()
    try:
        return fn(image_bytes, question=(question or "").strip() or None)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "latency_s": round(time.perf_counter() - start, 3)}


@app.post("/extract/ocr")
async def extract_ocr(file: UploadFile = File(...), question: str | None = Form(None)):
    return _timed(run_ocr_pipeline_detailed, await file.read(), question)


@app.post("/extract/vlm")
async def extract_vlm(file: UploadFile = File(...), question: str | None = Form(None)):
    return _timed(run_vlm_pipeline_detailed, await file.read(), question)


@app.post("/extract/compare")
async def extract_compare(file: UploadFile = File(...), question: str | None = Form(None)):
    image_bytes = await file.read()
    return {
        "ocr_llm": _timed(run_ocr_pipeline_detailed, image_bytes, question),
        "vlm": _timed(run_vlm_pipeline_detailed, image_bytes, question),
    }

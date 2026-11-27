"""FastAPI backend: joins the OCR+LLM and VLM pipelines in one API. Owner: (1)"""
import time

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile

from app.extraction.schema import Receipt
from app.ocr_pipeline.pipeline import run_ocr_pipeline
from app.vlm_pipeline.pipeline import run_vlm_pipeline

load_dotenv()

app = FastAPI(title="Receipt Extraction with LLMs")


@app.get("/health")
def health():
    return {"status": "ok"}


def _timed(fn, image_bytes: bytes) -> dict:
    start = time.perf_counter()
    result: Receipt = fn(image_bytes)
    return {"result": result.model_dump(), "latency_s": round(time.perf_counter() - start, 3)}


@app.post("/extract/ocr")
async def extract_ocr(file: UploadFile = File(...)):
    return _timed(run_ocr_pipeline, await file.read())


@app.post("/extract/vlm")
async def extract_vlm(file: UploadFile = File(...)):
    return _timed(run_vlm_pipeline, await file.read())


@app.post("/extract/compare")
async def extract_compare(file: UploadFile = File(...)):
    image_bytes = await file.read()
    return {
        "ocr_llm": _timed(run_ocr_pipeline, image_bytes),
        "vlm": _timed(run_vlm_pipeline, image_bytes),
    }

"""Talks to the FastAPI backend (app/main.py). Owner: (7) Frontend / UI Developer

The UI never imports the pipelines directly; it only calls the HTTP API, so the
interface always shows exactly what the backend returns.
"""
from __future__ import annotations

import mimetypes
import os
from pathlib import Path
from typing import Optional

import requests

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT_S = float(os.getenv("BACKEND_TIMEOUT_S", "300"))  # first OCR run loads the model

# mode -> endpoint
ENDPOINTS = {
    "compare": "/extract/compare",
    "ocr_llm": "/extract/ocr",
    "vlm": "/extract/vlm",
}


class BackendError(Exception):
    """A problem the user should see as a message, not as a crash."""


def health() -> bool:
    try:
        return requests.get(f"{BACKEND_URL}/health", timeout=3).ok
    except requests.RequestException:
        return False


def analyze(image_path: str, question: Optional[str], mode: str) -> dict:
    """Send the image (and question) to the backend.

    Always returns {method_key: block}, e.g. {"ocr_llm": {...}, "vlm": {...}},
    so the rest of the UI does not care which endpoint was called.
    """
    if mode not in ENDPOINTS:
        raise ValueError(f"unknown mode: {mode}")
    url = BACKEND_URL + ENDPOINTS[mode]
    mime = mimetypes.guess_type(image_path)[0] or "application/octet-stream"
    # The backend ignores form fields it does not know yet, so sending the
    # question is safe even before the endpoint accepts it.
    data = {"question": question} if question else {}

    try:
        with open(image_path, "rb") as f:
            response = requests.post(
                url,
                files={"file": (Path(image_path).name, f, mime)},
                data=data,
                timeout=TIMEOUT_S,
            )
    except requests.ConnectionError:
        raise BackendError(
            f"Cannot reach the backend at {BACKEND_URL}. Is it running? Start it with: python run.py"
        ) from None
    except requests.Timeout:
        raise BackendError(f"The backend did not answer within {TIMEOUT_S:.0f} seconds.") from None

    if not response.ok:
        raise BackendError(f"The backend returned HTTP {response.status_code}: {_detail(response)}")
    try:
        body = response.json()
    except ValueError:
        raise BackendError("The backend answered, but not with JSON.") from None

    return body if mode == "compare" else {mode: body}


def _detail(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail", response.text)
    except ValueError:
        detail = response.text
    return str(detail)[:300] or response.reason

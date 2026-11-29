from __future__ import annotations

import os

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3.8-flash"
TIMEOUT_MS = 60_000
RETRY_ATTEMPTS = 4
RETRY_STATUS_CODES = [408, 429, 500, 502, 503, 504]

_client = None


def http_options():
    from google.genai import types

    return types.HttpOptions(
        timeout=TIMEOUT_MS,
        retry_options=types.HttpRetryOptions(
            attempts=RETRY_ATTEMPTS,
            initial_delay=2.0,
            max_delay=30.0,
            http_status_codes=RETRY_STATUS_CODES,
        ),
    )


def get_client():
    global _client
    if _client is None:
        load_dotenv()
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and paste your own key."
            )
        from google import genai

        _client = genai.Client(api_key=api_key, http_options=http_options())
    return _client


def get_model() -> str:
    return os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL


def call_llm(prompt: str) -> str:
    from google.genai import types

    response = get_client().models.generate_content(
        model=get_model(),
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
        ),
    )
    return response.text or ""

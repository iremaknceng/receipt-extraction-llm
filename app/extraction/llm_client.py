from __future__ import annotations

import os

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3.8-flash"

_client = None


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

        _client = genai.Client(api_key=api_key)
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

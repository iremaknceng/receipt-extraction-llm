"""Pipeline B: image -> vision-language model (VLM) -> Receipt. Owner: (3)

The receipt image goes straight to the VLM together with the shared prompt from
app/extraction/prompts.py. The answer is validated (and retried if it is not
valid JSON) with app/extraction/retry.py, the same as in the OCR pipeline.

Choosing the model (in .env):
    VLM_PROVIDER=gemini            (default; "ollama" is a stub for later)
    VLM_MODEL=gemini-3.5-flash-lite (default for the gemini provider, same as pipeline A)
    GEMINI_API_KEY=...             (never written in code)

Quick test:
    python -m app.vlm_pipeline.pipeline data/samples/X51005676546.jpg
    python -m app.vlm_pipeline.pipeline data/samples/X51005676546.jpg "What is the total?"
"""
import json
import os
import sys
import time
from typing import Optional

from app.extraction.prompts import build_prompt
from app.extraction.retry import extract_with_retry
from app.extraction.schema import Receipt

DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash-lite",
    "ollama": "qwen2.5vl",  # not implemented yet, see call_ollama()
}


def get_provider() -> str:
    return os.environ.get("VLM_PROVIDER", "gemini").strip().lower()


def get_model(provider: str) -> str:
    return os.environ.get("VLM_MODEL") or DEFAULT_MODELS.get(provider, "")


def detect_mime_type(image_bytes: bytes) -> str:
    """Find the image type from its first bytes (the "magic number")."""
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    raise ValueError("Unsupported image format: only JPEG and PNG are accepted")


# ---------------------------------------------------------------------------
# Providers. Each one takes (image, mime type, prompt, model name) and returns
# (answer text, input tokens, output tokens).
# ---------------------------------------------------------------------------

_gemini_client = None  # created once, on the first call

GEMINI_TIMEOUT_MS = 90_000  # give up on one request after 90 s (default: wait forever)
GEMINI_ATTEMPTS = 3  # the SDK retries busy errors (429, 503...) up to 3 attempts in total


def get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        from google import genai  # imported here so the tests do not need a key
        from google.genai import types

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set (put it in .env)")
        _gemini_client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=GEMINI_TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(attempts=GEMINI_ATTEMPTS),
            ),
        )
    return _gemini_client


def call_gemini(image_bytes: bytes, mime_type: str, prompt: str, model: str):
    from google.genai import types

    response = get_gemini_client().models.generate_content(
        model=model,
        contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime_type), prompt],
        config=types.GenerateContentConfig(temperature=0),
    )
    usage = response.usage_metadata
    input_tokens = (usage.prompt_token_count or 0) if usage else 0
    # "Thinking" tokens are billed as output tokens, so they are added here.
    output_tokens = 0
    if usage:
        output_tokens = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return response.text or "", input_tokens, output_tokens


def call_ollama(image_bytes: bytes, mime_type: str, prompt: str, model: str):
    # TODO (3): open-source VLM (e.g. Qwen2.5-VL via Ollama or Hugging Face).
    # Send the image + prompt, return (text, input_tokens, output_tokens).
    raise NotImplementedError("VLM_PROVIDER=ollama is not implemented yet")


def call_vlm(provider: str, image_bytes: bytes, mime_type: str, prompt: str, model: str):
    if provider == "gemini":
        return call_gemini(image_bytes, mime_type, prompt, model)
    if provider == "ollama":
        return call_ollama(image_bytes, mime_type, prompt, model)
    raise ValueError(f"Unknown VLM_PROVIDER: {provider!r}")


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------


def run_vlm_pipeline_detailed(image_bytes: bytes, question: Optional[str] = None) -> dict:
    """For the UI (7) and the benchmark (8): receipt + attempts + latency + tokens.

    Returned dict:
        receipt       -> receipt fields (Receipt.model_dump, mode="json")
        attempts      -> how many model calls were needed for valid JSON (0 if none)
        error         -> last error message, or None
        model         -> "provider/model name" that was used
        latency_s     -> total time in seconds, retries included
        input_tokens  -> prompt + image tokens over all attempts (0 if unknown)
        output_tokens -> answer tokens over all attempts (0 if unknown)
    """
    provider = get_provider()
    model = get_model(provider)
    tokens = {"input": 0, "output": 0}
    calls = {"count": 0}
    start = time.perf_counter()

    def call_model(hint: str) -> str:
        # extract_with_retry calls this once per attempt; hint explains the last error
        calls["count"] += 1
        text, input_tokens, output_tokens = call_vlm(
            provider, image_bytes, mime_type, build_prompt(question, hint), model
        )
        tokens["input"] += input_tokens
        tokens["output"] += output_tokens
        return text

    receipt = Receipt()
    attempts = 0
    error = None
    try:
        mime_type = detect_mime_type(image_bytes)  # checked before any API call
        result = extract_with_retry(call_model)
        receipt = result.receipt or Receipt()
        attempts = result.attempts
        error = result.error
    except Exception as exc:  # API down, no key, bad image...: never crash the API
        attempts = calls["count"]
        error = f"{type(exc).__name__}: {exc}"

    return {
        "receipt": receipt.model_dump(mode="json"),
        "attempts": attempts,
        "error": error,
        "model": f"{provider}/{model}",
        "latency_s": round(time.perf_counter() - start, 3),
        "input_tokens": tokens["input"],
        "output_tokens": tokens["output"],
    }


def run_vlm_pipeline(image_bytes: bytes, question: Optional[str] = None) -> Receipt:
    details = run_vlm_pipeline_detailed(image_bytes, question=question)
    if details["error"]:
        print(f"[vlm] {details['error']}", file=sys.stderr)
    return Receipt.model_validate(details["receipt"])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python -m app.vlm_pipeline.pipeline receipt.jpg ["question"]')
        sys.exit(1)
    from dotenv import load_dotenv

    load_dotenv()
    with open(sys.argv[1], "rb") as f:
        image = f.read()
    question = sys.argv[2] if len(sys.argv) > 2 else None
    print(json.dumps(run_vlm_pipeline_detailed(image, question), indent=2, ensure_ascii=False))

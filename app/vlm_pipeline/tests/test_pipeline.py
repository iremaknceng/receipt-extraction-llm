"""Tests for the VLM pipeline. The Gemini API is replaced by fake functions:
no network, no API key needed."""
from datetime import date
from types import SimpleNamespace

import pytest

from app.extraction.schema import Receipt
from app.vlm_pipeline import pipeline

JPEG = b"\xff\xd8\xff\xe0" + b"fake image data"
PNG = b"\x89PNG\r\n\x1a\n" + b"fake image data"
VALID_JSON = '{"company": "Test Store", "date": "2026-11-27", "address": "Street 1", "total": "12.50"}'


@pytest.fixture(autouse=True)
def use_gemini(monkeypatch):
    monkeypatch.setenv("VLM_PROVIDER", "gemini")
    monkeypatch.delenv("VLM_MODEL", raising=False)


def fake_gemini(answers, prompts=None):
    """Return a fake call_gemini that gives the answers in order (10 in / 5 out tokens each)."""
    answers = iter(answers)

    def fake(image_bytes, mime_type, prompt, model):
        if prompts is not None:
            prompts.append(prompt)
        return next(answers), 10, 5

    return fake


def test_valid_json(monkeypatch):
    monkeypatch.setattr(pipeline, "call_gemini", fake_gemini([VALID_JSON]))
    details = pipeline.run_vlm_pipeline_detailed(JPEG)
    assert details["receipt"]["company"] == "Test Store"
    assert details["receipt"]["date"] == "2026-11-27"
    assert details["receipt"]["total"] == 12.5
    assert details["attempts"] == 1
    assert details["error"] is None
    assert details["model"] == "gemini/gemini-3.5-flash-lite"
    assert details["input_tokens"] == 10 and details["output_tokens"] == 5


def test_json_inside_code_fence(monkeypatch):
    fenced = "```json\n" + VALID_JSON + "\n```"
    monkeypatch.setattr(pipeline, "call_gemini", fake_gemini([fenced]))
    receipt = pipeline.run_vlm_pipeline(JPEG)
    assert isinstance(receipt, Receipt)
    assert receipt.company == "Test Store"
    assert receipt.date == date(2026, 11, 27)


def test_invalid_json_then_retry(monkeypatch):
    prompts = []
    monkeypatch.setattr(pipeline, "call_gemini", fake_gemini(["not json", VALID_JSON], prompts))
    details = pipeline.run_vlm_pipeline_detailed(JPEG)
    assert details["attempts"] == 2
    assert details["receipt"]["total"] == 12.5
    # the second prompt tells the model what was wrong
    assert "previous answer was invalid" in prompts[1]
    # tokens of both calls are added up
    assert details["input_tokens"] == 20 and details["output_tokens"] == 10


def test_api_exception_returns_empty_receipt(monkeypatch):
    def broken(image_bytes, mime_type, prompt, model):
        raise ConnectionError("network down")

    monkeypatch.setattr(pipeline, "call_gemini", broken)
    details = pipeline.run_vlm_pipeline_detailed(JPEG)
    assert details["receipt"] == Receipt().model_dump(mode="json")
    assert "ConnectionError" in details["error"]
    assert pipeline.run_vlm_pipeline(JPEG) == Receipt()


def test_question_goes_into_prompt(monkeypatch):
    prompts = []
    answer = '{"company": "A", "total": 5, "answer": "5", "evidence": "TOTAL 5.00"}'
    monkeypatch.setattr(pipeline, "call_gemini", fake_gemini([answer], prompts))
    receipt = pipeline.run_vlm_pipeline(JPEG, question="What is the total?")
    assert "User question: What is the total?" in prompts[0]
    assert receipt.answer == "5"


def test_unsupported_image_is_not_sent(monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline, "call_gemini", lambda *args: calls.append(args))
    details = pipeline.run_vlm_pipeline_detailed(b"GIF89a...")
    assert calls == []
    assert "Unsupported image format" in details["error"]


def test_detect_mime_type():
    assert pipeline.detect_mime_type(JPEG) == "image/jpeg"
    assert pipeline.detect_mime_type(PNG) == "image/png"


def test_second_provider_is_a_stub(monkeypatch):
    monkeypatch.setenv("VLM_PROVIDER", "ollama")
    details = pipeline.run_vlm_pipeline_detailed(JPEG)
    assert "NotImplementedError" in details["error"]
    assert details["model"] == "ollama/qwen2.5vl"


def test_vlm_model_env_overrides_default(monkeypatch):
    monkeypatch.setenv("VLM_MODEL", "gemini-other")
    monkeypatch.setattr(pipeline, "call_gemini", fake_gemini([VALID_JSON]))
    assert pipeline.run_vlm_pipeline_detailed(JPEG)["model"] == "gemini/gemini-other"


def test_call_gemini_reads_tokens(monkeypatch):
    """call_gemini itself, with a fake client instead of the real Google one."""
    sent = {}

    def generate_content(model, contents, config):
        sent.update(model=model, contents=contents, config=config)
        usage = SimpleNamespace(prompt_token_count=300, candidates_token_count=40,
                                thoughts_token_count=7)
        return SimpleNamespace(text=VALID_JSON, usage_metadata=usage)

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(pipeline, "get_gemini_client", lambda: fake_client)

    text, input_tokens, output_tokens = pipeline.call_gemini(JPEG, "image/jpeg", "prompt", "m")
    assert text == VALID_JSON
    assert (input_tokens, output_tokens) == (300, 47)
    assert sent["config"].temperature == 0
    assert sent["contents"][0].inline_data.mime_type == "image/jpeg"


def test_call_gemini_without_usage_metadata(monkeypatch):
    response = SimpleNamespace(text=VALID_JSON, usage_metadata=None)
    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: response))
    monkeypatch.setattr(pipeline, "get_gemini_client", lambda: fake_client)
    assert pipeline.call_gemini(JPEG, "image/jpeg", "prompt", "m") == (VALID_JSON, 0, 0)


def test_client_has_timeout_and_retries(monkeypatch):
    """The Gemini client must not wait forever on a slow or busy server."""
    from google import genai

    created = {}
    monkeypatch.setattr(genai, "Client", lambda **kwargs: created.update(kwargs) or "client")
    monkeypatch.setattr(pipeline, "_gemini_client", None)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    assert pipeline.get_gemini_client() == "client"
    assert created["http_options"].timeout == pipeline.GEMINI_TIMEOUT_MS
    assert created["http_options"].retry_options.attempts == pipeline.GEMINI_ATTEMPTS


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(pipeline, "_gemini_client", None)
    details = pipeline.run_vlm_pipeline_detailed(JPEG)
    assert "GEMINI_API_KEY is not set" in details["error"]

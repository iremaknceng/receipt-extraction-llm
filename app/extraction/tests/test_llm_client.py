import pytest

from app.extraction import llm_client
from app.extraction.retry import extract_from_ocr_text
from app.vlm_pipeline import pipeline as vlm


class FakeUsage:
    def __init__(self, prompt, candidates, thoughts):
        self.prompt_token_count = prompt
        self.candidates_token_count = candidates
        self.thoughts_token_count = thoughts


class FakeResponse:
    def __init__(self, text, usage=None):
        self.text = text
        self.usage_metadata = usage


class FakeModels:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate_content(self, *, model, contents, config=None):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return self.responses.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.models = FakeModels(responses)


@pytest.fixture
def no_dotenv(monkeypatch):
    monkeypatch.setattr(llm_client, "load_dotenv", lambda: None)
    monkeypatch.delenv("VLM_PROVIDER", raising=False)
    monkeypatch.delenv("VLM_MODEL", raising=False)


@pytest.fixture
def fake_client(monkeypatch, no_dotenv):
    def install(*responses):
        responses = [r if isinstance(r, FakeResponse) else FakeResponse(r) for r in responses]
        client = FakeClient(responses)
        monkeypatch.setattr(llm_client, "get_client", lambda: client)
        return client

    return install


def test_missing_key_raises_clear_error(monkeypatch, no_dotenv):
    monkeypatch.setattr(vlm, "_gemini_client", None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm_client.call_llm("hello")


def test_uses_the_same_gemini_client_as_the_vlm_pipeline(monkeypatch, no_dotenv):
    shared = object()
    monkeypatch.setattr(vlm, "_gemini_client", shared)
    assert llm_client.get_client() is shared


def test_default_model_is_the_vlm_default(no_dotenv):
    assert llm_client.get_model() == vlm.DEFAULT_MODELS["gemini"]


def test_vlm_model_setting_also_changes_the_ocr_model(monkeypatch, no_dotenv):
    monkeypatch.setenv("VLM_MODEL", "gemini-some-model")
    assert llm_client.get_model() == "gemini-some-model"


def test_ollama_vlm_setting_does_not_leak_into_the_ocr_model(monkeypatch, no_dotenv):
    monkeypatch.setenv("VLM_PROVIDER", "ollama")
    monkeypatch.setenv("VLM_MODEL", "qwen2.5vl")
    assert llm_client.get_model() == vlm.DEFAULT_MODELS["gemini"]


def test_call_llm_sends_prompt_with_same_config_as_vlm(fake_client):
    client = fake_client('{"company": "A"}')
    assert llm_client.call_llm("PROMPT TEXT") == '{"company": "A"}'
    call = client.models.calls[0]
    assert call["contents"] == "PROMPT TEXT"
    assert call["model"] == vlm.DEFAULT_MODELS["gemini"]
    assert call["config"].temperature == 0
    assert call["config"].response_mime_type is None


def test_empty_response_becomes_empty_string(fake_client):
    fake_client(None)
    assert llm_client.call_llm("x") == ""


def test_gemini_llm_counts_calls_and_tokens(fake_client):
    fake_client(
        FakeResponse("not json", FakeUsage(100, 10, 5)),
        FakeResponse('{"company": "A", "total": "12,50"}', FakeUsage(120, 20, None)),
    )
    llm = llm_client.GeminiLLM()
    result = extract_from_ocr_text("MARKET A TOPLAM *12,50", llm)
    assert result.receipt.total == 12.5
    assert llm.calls == 2
    assert llm.input_tokens == 220
    assert llm.output_tokens == 35
    assert llm.model == vlm.DEFAULT_MODELS["gemini"]


def test_missing_usage_counts_as_zero_tokens(fake_client):
    fake_client("{}")
    llm = llm_client.GeminiLLM(model="m")
    llm("x")
    assert (llm.calls, llm.input_tokens, llm.output_tokens) == (1, 0, 0)


def test_call_llm_works_as_pipeline_llm(fake_client):
    client = fake_client("no json here", '{"company": "A", "total": "12,50"}')
    result = extract_from_ocr_text("MARKET A TOPLAM *12,50", llm_client.call_llm)
    assert result.receipt.total == 12.5
    assert result.attempts == 2
    assert "MARKET A TOPLAM *12,50" in client.models.calls[0]["contents"]

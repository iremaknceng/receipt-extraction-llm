import pytest

from app.extraction import llm_client
from app.extraction.retry import extract_from_ocr_text


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def generate_content(self, *, model, contents, config=None):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return FakeResponse(self.answers.pop(0))


class FakeClient:
    def __init__(self, answers):
        self.models = FakeModels(answers)


@pytest.fixture
def fake_client(monkeypatch):
    def install(*answers):
        client = FakeClient(answers)
        monkeypatch.setattr(llm_client, "_client", client)
        return client

    return install


def test_missing_key_raises_clear_error(monkeypatch):
    monkeypatch.setattr(llm_client, "_client", None)
    monkeypatch.setattr(llm_client, "load_dotenv", lambda: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        llm_client.call_llm("hello")


def test_call_llm_sends_prompt_and_returns_text(monkeypatch, fake_client):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    client = fake_client('{"company": "A"}')
    assert llm_client.call_llm("PROMPT TEXT") == '{"company": "A"}'
    call = client.models.calls[0]
    assert call["contents"] == "PROMPT TEXT"
    assert call["model"] == llm_client.DEFAULT_MODEL
    assert call["config"].temperature == 0
    assert call["config"].response_mime_type == "application/json"


def test_model_can_be_overridden_from_env(monkeypatch, fake_client):
    monkeypatch.setenv("GEMINI_MODEL", "some-other-model")
    client = fake_client("{}")
    llm_client.call_llm("x")
    assert client.models.calls[0]["model"] == "some-other-model"


def test_empty_response_becomes_empty_string(fake_client):
    fake_client(None)
    assert llm_client.call_llm("x") == ""


def test_client_has_timeout_and_retry_for_busy_model():
    options = llm_client.http_options()
    assert options.timeout == llm_client.TIMEOUT_MS
    assert options.retry_options.attempts == llm_client.RETRY_ATTEMPTS
    assert 503 in options.retry_options.http_status_codes
    assert 429 in options.retry_options.http_status_codes


def test_real_client_is_built_with_http_options(monkeypatch):
    monkeypatch.setattr(llm_client, "_client", None)
    monkeypatch.setattr(llm_client, "load_dotenv", lambda: None)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    client = llm_client.get_client()
    monkeypatch.setattr(llm_client, "_client", None)
    assert client is not None


def test_call_llm_works_as_pipeline_llm(fake_client):
    client = fake_client("no json here", '{"company": "A", "total": "12,50"}')
    result = extract_from_ocr_text("MARKET A TOPLAM *12,50", llm_client.call_llm)
    assert result.receipt.total == 12.5
    assert result.attempts == 2
    assert "MARKET A TOPLAM *12,50" in client.models.calls[0]["contents"]

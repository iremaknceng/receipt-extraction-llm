import pytest

pytest.importorskip("cv2")

from app.extraction import llm_client
from app.extraction.schema import Receipt
from app.ocr_pipeline import pipeline as ocr
from app.vlm_pipeline import pipeline as vlm

VLM_KEYS = {"receipt", "attempts", "error", "model", "latency_s", "input_tokens", "output_tokens"}


class FakeUsage:
    prompt_token_count = 50
    candidates_token_count = 7
    thoughts_token_count = 3


class FakeResponse:
    def __init__(self, text):
        self.text = text
        self.usage_metadata = FakeUsage()


class FakeModels:
    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts = []

    def generate_content(self, *, model, contents, config=None):
        self.prompts.append(contents)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return FakeResponse(answer)


class FakeClient:
    def __init__(self, answers):
        self.models = FakeModels(answers)


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setattr(llm_client, "load_dotenv", lambda: None)
    monkeypatch.delenv("VLM_PROVIDER", raising=False)
    monkeypatch.delenv("VLM_MODEL", raising=False)
    monkeypatch.setattr(ocr, "ocr_text", lambda image_bytes: "MARKET A\nTOPLAM *12,50")

    def install(*answers):
        client = FakeClient(answers)
        monkeypatch.setattr(llm_client, "get_client", lambda: client)
        return client

    return install


def test_detailed_uses_gemini_by_default_and_matches_vlm_keys(setup):
    client = setup('{"company": "MARKET A", "date": "27.11.2026", "total": "12,50"}')
    details = ocr.run_ocr_pipeline_detailed(b"img", question="Toplam ne?")
    assert VLM_KEYS <= details.keys()
    assert details["receipt"]["total"] == 12.5
    assert details["receipt"]["date"] == "2026-11-27"
    assert details["ocr_text"] == "MARKET A\nTOPLAM *12,50"
    assert details["attempts"] == 1
    assert details["error"] is None
    assert details["model"] == f"gemini/{vlm.DEFAULT_MODELS['gemini']}"
    assert details["input_tokens"] == 50 and details["output_tokens"] == 10
    assert details["latency_s"] >= details["ocr_latency_s"] >= 0
    assert "Toplam ne?" in client.models.prompts[0]


def test_tokens_add_up_over_retries(setup):
    setup("not json", '{"company": "A"}')
    details = ocr.run_ocr_pipeline_detailed(b"img")
    assert details["attempts"] == 2
    assert details["input_tokens"] == 100 and details["output_tokens"] == 20


def test_api_failure_does_not_crash(setup):
    setup(RuntimeError("GEMINI_API_KEY is not set (put it in .env)"))
    details = ocr.run_ocr_pipeline_detailed(b"img")
    assert details["receipt"] == Receipt().model_dump(mode="json")
    assert "GEMINI_API_KEY" in details["error"]
    assert details["attempts"] == 1
    assert details["ocr_text"] == "MARKET A\nTOPLAM *12,50"


def test_run_ocr_pipeline_returns_empty_receipt_and_logs_on_failure(setup, capsys):
    setup(RuntimeError("busy"))
    receipt = ocr.run_ocr_pipeline(b"img")
    assert receipt == Receipt()
    assert "[ocr] RuntimeError: busy" in capsys.readouterr().err


def test_unreadable_image_does_not_crash(setup, monkeypatch):
    def broken(image_bytes):
        raise ValueError("Görsel okunamadı")

    monkeypatch.setattr(ocr, "ocr_text", broken)
    setup()
    details = ocr.run_ocr_pipeline_detailed(b"not an image")
    assert details["attempts"] == 0
    assert details["error"].startswith("ValueError")


def test_run_ocr_pipeline_returns_receipt(setup):
    setup('{"company": "MARKET A", "total": 12.5}')
    receipt = ocr.run_ocr_pipeline(b"img")
    assert isinstance(receipt, Receipt)
    assert receipt.company == "MARKET A" and receipt.total == 12.5


def test_custom_llm_still_works(setup):
    details = ocr.run_ocr_pipeline_detailed(b"img", llm=lambda prompt: '{"company": "B"}')
    assert details["receipt"]["company"] == "B"
    assert details["model"] == "custom"
    assert details["input_tokens"] == 0

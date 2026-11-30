"""Tests for the UI helpers (no Gradio needed). Run: pytest ui/tests"""
import pytest
import requests

from ui import client, ground_truth, render

EMPTY = {"company": None, "date": None, "address": None, "total": None, "answer": None, "evidence": None}


def block(latency=1.0, **fields):
    return {"result": {**EMPTY, **fields}, "latency_s": latency}


# ---------------------------------------------------------------- unpack

def test_unpack_current_api_shape():
    r = render.unpack(block(2.5, company="Migros", total=12.5))
    assert r["fields"]["company"] == "Migros"
    assert r["fields"]["total"] == 12.5
    assert r["latency_s"] == 2.5
    assert r["error"] is None and r["ocr_text"] is None


def test_unpack_detailed_shape_nested_under_result():
    b = {"result": {"receipt": {**EMPTY, "total": 5.0}, "ocr_text": "TOPLAM 5,00",
                    "attempts": 2, "partial": False, "error": None}, "latency_s": 3.0}
    r = render.unpack(b)
    assert r["fields"]["total"] == 5.0
    assert r["ocr_text"] == "TOPLAM 5,00"
    assert r["attempts"] == 2
    assert render.status(r) == ("ok", "OK after 2 attempts")


def test_unpack_partial_is_a_warning_not_a_failure():
    b = {"result": {"receipt": {**EMPTY, "company": "A"}, "partial": True, "error": "bad date"}}
    r = render.unpack(b)
    assert r["error"] is None
    assert render.status(r)[0] == "partial"


def test_unpack_error_block_and_failed_detailed_result():
    assert render.status(render.unpack({"error": "VLM quota exceeded"})) == ("error", "Failed")
    failed = {"result": {"receipt": None, "error": "no JSON", "partial": False}}
    assert render.status(render.unpack(failed))[0] == "error"
    assert render.status(render.unpack(None))[0] == "error"


def test_status_empty_when_everything_is_null():
    assert render.status(render.unpack(block()))[0] == "empty"


# ---------------------------------------------------------------- HTML

def test_cards_show_answer_and_escape_html():
    results = {"ocr_llm": render.unpack(block(answer="<b>12.50</b>", evidence="TOPLAM 12,50"))}
    out = render.cards(results, "What is the total?")
    assert "&lt;b&gt;12.50&lt;/b&gt;" in out and "<b>12.50</b>" not in out
    assert "TOPLAM 12,50" in out and "1.00 s" in out


def test_table_agreement_and_ground_truth():
    gold = {"id": "X", "company": "MIGROS TICARET A.S.", "company_aliases": ["MIGROS"],
            "address": "ISTANBUL", "date": "2026-11-27", "total": "123.50", "_source": "test"}
    results = {
        "ocr_llm": render.unpack(block(company="Migros", date="2026-11-27", total=123.5)),
        "vlm": render.unpack(block(company="Migros", date="2026-11-26", total=123.5,
                                   address="ISTANBUL")),
    }
    out = render.table(results, gold)
    assert "Methods agree</span><i></i><b>2/4" in out   # company + total (date differs, address one-sided)
    assert "OCR + LLM correct</span><i></i><b>3/4" in out  # address missing
    assert "VLM correct</span><i></i><b>3/4" in out        # date wrong
    assert "123.50" in out and "Expected" in out


def test_table_single_method_has_no_agreement_column():
    out = render.table({"vlm": render.unpack(block(total=1))}, None)
    assert "Agree<" not in out and "1.00" in out


def test_table_skips_failed_methods():
    results = {"ocr_llm": render.unpack({"error": "boom"}), "vlm": render.unpack(block(total=2))}
    out = render.table(results, None)
    assert "Agree<" not in out and "OCR + LLM" not in out
    assert render.table({"vlm": render.unpack({"error": "x"})}, None) == ""


def test_ocr_text_messages():
    assert "not run" in render.ocr_text({"vlm": render.unpack(block())})
    assert "does not return" in render.ocr_text({"ocr_llm": render.unpack(block())})


# ---------------------------------------------------------------- ground truth

def test_lookup_matches_by_file_stem_whatever_the_folder_or_extension():
    gold = ground_truth.lookup("/tmp/gradio/abc123/TR001.png")
    assert gold["id"] == "TR001" and gold["total"] == "595.00"
    assert ground_truth.lookup("/tmp/unknown.jpg") is None
    assert ground_truth.lookup(None) is None


def test_samples_are_normalised_like_the_backend():
    gold = ground_truth.lookup("X51005676546.jpg")
    assert gold["date"] == "2018-01-11"   # raw label: 11/01/2018
    assert gold["total"] == pytest.approx(21.2)


def test_examples_exist_and_hard_cases_come_first():
    rows = ground_truth.examples()
    assert len(rows) >= 20
    first = ground_truth.lookup(rows[0])
    assert first["difficulty"] in ("trap", "hard")


# ---------------------------------------------------------------- client

class FakeResponse:
    def __init__(self, status=200, body=None, text=""):
        self.status_code, self._body, self.text, self.reason = status, body, text, "Error"
        self.ok = status < 400

    def json(self):
        if self._body is None:
            raise ValueError
        return self._body


def test_client_sends_question_and_wraps_single_mode(monkeypatch, tmp_path):
    img = tmp_path / "r.jpg"
    img.write_bytes(b"x")
    sent = {}

    def fake_post(url, files, data, timeout):
        sent.update(url=url, data=data, name=files["file"][0])
        return FakeResponse(body={"result": EMPTY, "latency_s": 1})

    monkeypatch.setattr(client.requests, "post", fake_post)
    out = client.analyze(str(img), "What is the total?", "vlm")
    assert sent["url"].endswith("/extract/vlm")
    assert sent["data"] == {"question": "What is the total?"}
    assert set(out) == {"vlm"}


def test_client_turns_failures_into_readable_errors(monkeypatch, tmp_path):
    img = tmp_path / "r.jpg"
    img.write_bytes(b"x")

    def refuse(*a, **k):
        raise requests.ConnectionError

    monkeypatch.setattr(client.requests, "post", refuse)
    with pytest.raises(client.BackendError, match="python run.py"):
        client.analyze(str(img), None, "compare")

    monkeypatch.setattr(client.requests, "post",
                        lambda *a, **k: FakeResponse(500, {"detail": "pipeline crashed"}))
    with pytest.raises(client.BackendError, match="HTTP 500: pipeline crashed"):
        client.analyze(str(img), None, "compare")


def test_both_empty_fields_do_not_count_as_agreement():
    results = {"ocr_llm": render.unpack(block()), "vlm": render.unpack(block(total=3))}
    out = render.table(results, None)
    assert "Methods agree</span><i></i><b>0/1" in out
    nothing = render.table({"ocr_llm": render.unpack(block()), "vlm": render.unpack(block())}, None)
    assert "Methods agree" not in nothing


def test_furkans_detailed_shape_with_error_but_values_is_partial():
    # run_ocr_pipeline_detailed returns no "partial" key, only receipt + error
    b = {"result": {"receipt": {**EMPTY, "company": "A"}, "ocr_text": "A", "attempts": 3,
                    "error": "unparseable date"}, "latency_s": 1}
    r = render.unpack(b)
    assert render.status(r)[0] == "partial" and r["error"] is None
    empty = {"result": {"receipt": EMPTY, "ocr_text": "A", "attempts": 3, "error": "no JSON"}}
    assert render.status(render.unpack(empty))[0] == "error"
    not_connected = {"result": {"receipt": EMPTY, "ocr_text": "A", "attempts": 0, "error": None}}
    assert render.status(render.unpack(not_connected))[0] == "empty"
    assert render.ocr_text({"ocr_llm": render.unpack(not_connected)}) == "A"


def test_card_shows_model_and_tokens_and_long_answers_use_body_font():
    b = {"receipt": {**EMPTY, "total": 5.0, "answer": "The receipt was issued on 17 October 2026."},
         "latency_s": 2.0, "model": "gemini/gemini-3.5-flash", "input_tokens": 1529, "output_tokens": 578}
    out = render.cards({"vlm": render.unpack(b)}, "When?")
    assert "1,529 in / 578 out tokens" in out
    assert "<dt>gemini-3.5-flash</dt><dd>Google Gemini API, cloud</dd>" in out
    assert 'class="rx-a long"' in out
    short = render.cards({"vlm": render.unpack({**b, "receipt": {**EMPTY, "answer": "1600.17"}})}, "Total?")
    assert 'class="rx-a">1600.17' in short


def test_usage_line_is_empty_without_data():
    assert render.usage_line(render.unpack(block())) == ""
    assert render.usage_line(render.unpack({"receipt": EMPTY, "model": "custom"})) == ""


def test_example_captions_only_mark_hard_and_trap_receipts():
    assert ground_truth.caption("x/TR016.jpg") == "Trap"
    assert ground_truth.caption("TR003.jpg") == "Hard"
    assert ground_truth.caption("TR001.jpg") is None
    assert ground_truth.caption("X51005676546.jpg") is None
    assert ground_truth.caption("unknown.png") is None


def test_run_steps_show_where_each_part_runs():
    ocr = render.unpack({"receipt": EMPTY, "model": "gemini/gemini-3.5-flash-lite"})
    assert render.run_steps("ocr_llm", ocr) == [
        ("EasyOCR (en, tr)", "this computer, CPU"),
        ("gemini-3.5-flash-lite", "Google Gemini API, cloud"),
    ]
    assert render.run_steps("vlm", render.unpack({"receipt": EMPTY, "model": "ollama/qwen2.5vl"})) == [
        ("qwen2.5vl", "Ollama, this computer")]
    assert render.run_steps("vlm", render.unpack({"error": "x"})) == []


def test_ocr_step_text_still_matches_the_ocr_pipeline_code():
    # If (2) changes the OCR engine, languages or GPU use, update LOCAL_STEPS in ui/render.py.
    from pathlib import Path
    code = (Path(__file__).resolve().parents[2] / "app" / "ocr_pipeline" / "pipeline.py").read_text(encoding="utf-8")
    assert 'easyocr.Reader(["en", "tr"], gpu=False)' in code

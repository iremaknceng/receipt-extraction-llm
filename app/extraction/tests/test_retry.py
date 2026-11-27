from datetime import date

from app.extraction.retry import extract_from_ocr_text, extract_with_retry, parse_model_output


def test_parse_code_fence_and_mixed_formats():
    raw = """```json
    {"company": "Test Store", "date": "26.11.2026", "address": "Test Street 1",
     "total": "1.250,50 TL"}
    ```"""
    receipt = parse_model_output(raw)
    assert receipt.company == "Test Store"
    assert receipt.date == date(2026, 11, 26)
    assert receipt.total == 1250.5


def test_missing_fields_become_none():
    receipt = parse_model_output('{"company": "A", "date": "null", "total": null}')
    assert receipt.date is None and receipt.address is None and receipt.total is None


def test_answer_and_evidence_fields():
    receipt = parse_model_output(
        '{"company": "A", "total": 5, "answer": "5 TL", "evidence": "TOPLAM *5,00"}'
    )
    assert receipt.answer == "5 TL" and receipt.evidence == "TOPLAM *5,00"
    assert parse_model_output('{"company": "A"}').answer is None


def test_retry_recovers():
    answers = iter(["not json", '{"company": "A", "total": "10,00"}'])
    result = extract_with_retry(lambda hint: next(answers))
    assert result.attempts == 2
    assert result.receipt.total == 10.0
    assert len(result.errors) == 1


def test_retry_on_invalid_date_value():
    answers = iter(['{"company": "A", "date": "2026-13-45"}', '{"company": "A", "date": "2026-11-13"}'])
    result = extract_with_retry(lambda hint: next(answers))
    assert result.attempts == 2
    assert result.receipt.date == date(2026, 11, 13)
    assert "unparseable date" in result.errors[0]


def test_retry_gives_up_and_keeps_raw_output():
    result = extract_with_retry(lambda hint: "broken", max_retries=3)
    assert result.receipt is None
    assert result.attempts == 3
    assert result.error
    assert result.raw_output == "broken"
    assert len(result.errors) == 3


def test_extract_from_ocr_text_passes_text_question_and_retry_hint():
    seen_prompts = []
    answers = iter(["oops", '{"company": "A", "total": 5, "answer": "5 TL"}'])

    def fake_llm(prompt):
        seen_prompts.append(prompt)
        return next(answers)

    result = extract_from_ocr_text("MARKET A TOTAL 5.00", fake_llm, question="How much was paid?")
    assert result.receipt.total == 5.0 and result.receipt.answer == "5 TL"
    assert "MARKET A TOTAL 5.00" in seen_prompts[0]
    assert "How much was paid?" in seen_prompts[0]
    assert "invalid" in seen_prompts[1]


def test_last_attempt_keeps_valid_fields_and_nulls_the_broken_one():
    raw = '{"company": "A", "date": "2026-13-45", "total": "12,50"}'
    result = extract_with_retry(lambda hint: raw, max_retries=3)
    assert result.attempts == 3
    assert result.partial is True
    assert result.receipt.company == "A"
    assert result.receipt.total == 12.5
    assert result.receipt.date is None
    assert "date" in result.field_errors
    assert result.raw_output == raw
    assert len(result.errors) == 3


def test_clean_result_is_not_partial():
    result = extract_with_retry(lambda hint: '{"company": "A"}')
    assert result.partial is False and result.field_errors == {}


def test_broken_json_is_not_partial():
    result = extract_with_retry(lambda hint: "broken", max_retries=2)
    assert result.receipt is None and result.partial is False

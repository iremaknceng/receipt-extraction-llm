from datetime import date

from app.extraction.retry import ExtractionResult, extract_from_ocr_text
from app.extraction.schema import Receipt

VALID_JSON = (
    '{"company": "TEST MARKET A.S.", "date": "2026-11-27", '
    '"address": "TEST MAH. TEST CAD. NO:1 ISTANBUL", "total": "1.250,50"}'
)


def test_pipeline_call_with_valid_output():
    def llm(prompt):
        return VALID_JSON

    ocr_text = "TEST MARKET A.S.\nTOPLAM *1.250,50"
    result = extract_from_ocr_text(ocr_text, llm, question=None)
    assert isinstance(result, ExtractionResult)
    assert isinstance(result.receipt, Receipt)
    assert result.receipt.company == "TEST MARKET A.S."
    assert result.receipt.date == date(2026, 11, 27)
    assert result.receipt.total == 1250.5
    assert result.attempts == 1
    assert result.receipt.model_dump()["total"] == 1250.5


def test_pipeline_call_recovers_after_invalid_output():
    prompts = []
    answers = iter(["Sure! Here is the receipt data.", VALID_JSON])

    def llm(prompt):
        prompts.append(prompt)
        return next(answers)

    result = extract_from_ocr_text("SOME OCR TEXT", llm, question=None)
    assert result.receipt is not None
    assert result.receipt.total == 1250.5
    assert result.attempts == 2
    assert len(prompts) == 2
    assert "SOME OCR TEXT" in prompts[1]
    assert "invalid" in prompts[1]

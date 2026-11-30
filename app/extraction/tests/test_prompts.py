from app.extraction.prompts import FIELD_RULES, build_ocr_prompt, build_prompt


def test_prompt_contains_labeling_rules():
    prompt = build_prompt()
    assert "MERKEZ ADRESI" in prompt
    assert "TOPKDV" in prompt
    assert "person's name" in prompt
    assert "User question" not in prompt
    assert "User question: Why?" in build_prompt(question="Why?")


def test_build_ocr_prompt_without_hint():
    prompt = build_ocr_prompt("SOME TEXT")
    assert "SOME TEXT" in prompt and "invalid" not in prompt


def test_prompt_contains_answer_rules():
    prompt = build_prompt(question="How many people ate?")
    assert "If the answer is not on the receipt, set answer to null." in prompt
    assert "just the value when the question asks for one" in prompt
    assert "otherwise one short sentence" in prompt
    assert "If no question is given, set both to null." in prompt


def test_prompt_contains_registered_company_rule():
    prompt = build_prompt()
    assert "registered company name" in prompt
    assert "even below the address, include it" in prompt
    for suffix in ["SDN BHD", "BHD", "S/B", "A.S.", "LTD. STI."]:
        assert suffix in prompt
    assert "Keep a brand name printed together with the registered name" in prompt
    assert "printed above the address" not in FIELD_RULES

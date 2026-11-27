from __future__ import annotations

import json
import re
from typing import Callable, Optional

from pydantic import BaseModel, Field, ValidationError

from app.extraction.prompts import build_ocr_prompt
from app.extraction.schema import Receipt


def load_json_object(raw: str) -> dict:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in model output")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("Model output is not a JSON object")
    return data


def parse_model_output(raw: str) -> Receipt:
    return Receipt.model_validate(load_json_object(raw))


def parse_model_output_lenient(raw: str) -> tuple[Receipt, dict[str, str]]:
    data = load_json_object(raw)
    valid_fields = {}
    field_errors = {}
    for name in Receipt.model_fields:
        if name not in data:
            continue
        try:
            Receipt.model_validate({name: data[name]})
            valid_fields[name] = data[name]
        except ValidationError as exc:
            field_errors[name] = str(exc)[:200]
    return Receipt.model_validate(valid_fields), field_errors


class ExtractionResult(BaseModel):
    receipt: Optional[Receipt] = None
    attempts: int
    error: Optional[str] = None
    errors: list[str] = Field(default_factory=list)
    raw_output: Optional[str] = None
    partial: bool = False
    field_errors: dict[str, str] = Field(default_factory=dict)


def extract_with_retry(
    call_model: Callable[[str], str], max_retries: int = 3
) -> ExtractionResult:
    hint = ""
    errors: list[str] = []
    raw = None
    for attempt in range(1, max_retries + 1):
        raw = call_model(hint)
        try:
            receipt = parse_model_output(raw)
            return ExtractionResult(
                receipt=receipt, attempts=attempt, errors=errors, raw_output=raw
            )
        except (ValueError, ValidationError) as exc:
            message = str(exc)[:300]
            errors.append(message)
            hint = f"Your previous answer was invalid ({message}). Return only valid JSON."
    last_error = errors[-1] if errors else None
    try:
        receipt, field_errors = parse_model_output_lenient(raw)
    except (ValueError, ValidationError):
        receipt, field_errors = None, {}
    if receipt is not None and field_errors:
        return ExtractionResult(
            receipt=receipt,
            attempts=max_retries,
            error=last_error,
            errors=errors,
            raw_output=raw,
            partial=True,
            field_errors=field_errors,
        )
    return ExtractionResult(
        receipt=None,
        attempts=max_retries,
        error=last_error,
        errors=errors,
        raw_output=raw,
    )


def extract_from_ocr_text(
    ocr_text: str,
    llm: Callable[[str], str],
    question: Optional[str] = None,
    max_retries: int = 3,
) -> ExtractionResult:
    return extract_with_retry(
        lambda hint: llm(build_ocr_prompt(ocr_text, hint=hint, question=question)),
        max_retries=max_retries,
    )

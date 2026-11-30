from __future__ import annotations

from typing import Optional

SCHEMA_PROMPT = (
    "Extract the following fields from the receipt and return ONLY valid JSON:\n"
    '{"company": str|null, "date": "YYYY-MM-DD"|null, "address": str|null, '
    '"total": number|null, "answer": str|null, "evidence": str|null}\n'
    "Use null for any field that is not visible. Do not guess or invent values. "
    "The receipt may be in Turkish, English or Malay."
)

FIELD_RULES = (
    "Field rules:\n"
    "- company: the business name printed on the receipt, joined into one line, exactly as "
    "printed. If a registered company name (for example ending in SDN BHD, BHD, S/B, A.S., "
    "LTD. STI.) is printed anywhere on the receipt, even below the address, include it. "
    "Keep a brand name printed together with the registered name. Do not include a "
    "person's name, branch or store name lines, or logos.\n"
    "- address: the seller's address block, from neighborhood to city or district, joined "
    "into one line, exactly as printed. Do not include tax office or tax number, phone, "
    "e-mail, website, MERSIS or trade registry number, or a store code at the start. "
    "Ignore a second address labelled head office (MERKEZ ADRESI) and any customer address.\n"
    "- date: the sale date as YYYY-MM-DD. If there are several dates (for example the sale "
    "and a bank slip), use the sale date. Use null if it cannot be read.\n"
    "- total: the amount the customer paid, tax included and discounts applied (the TOPLAM "
    "or amount-to-pay line). Do not use cash given, change, the subtotal without tax, or "
    "the tax amount (TOPKDV). Write it as a number with a dot as the decimal separator and "
    "no thousands separator, for example 1600.17 for 1.600,17. It can be negative for "
    "refunds: keep the minus sign.\n"
    "- answer and evidence: if a user question is given, answer it using only the receipt "
    "and put the supporting receipt text in evidence. If the answer is not on the receipt, "
    "set answer to null. Keep answer short: just the value when the question asks for one, "
    "otherwise one short sentence. If no question is given, set both to null."
)


def build_prompt(question: Optional[str] = None, hint: str = "") -> str:
    parts = [SCHEMA_PROMPT, FIELD_RULES]
    if question:
        parts.append(f"User question: {question}")
    if hint:
        parts.append(hint)
    return "\n\n".join(parts)


def build_ocr_prompt(ocr_text: str, hint: str = "", question: Optional[str] = None) -> str:
    parts = [build_prompt(question), "Receipt text:", ocr_text]
    if hint:
        parts.append(hint)
    return "\n\n".join(parts)

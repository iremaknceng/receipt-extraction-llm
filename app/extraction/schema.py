from __future__ import annotations

import datetime as dt
import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

NULL_STRINGS = {"", "null", "none", "n/a", "na", "-", "unknown"}

MONTH_NUMBERS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

TIME_SUFFIX = re.compile(r"[\sT]+\d{1,2}:\d{2}(?::\d{2})?.*$")
TOKENS = re.compile(r"[A-Za-z]+|\d+")


def is_missing(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in NULL_STRINGS)


def parse_amount(value) -> Optional[float]:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)

    cleaned = re.sub(r"[^\d.,\-]", "", str(value))
    if not re.search(r"\d", cleaned):
        return None
    if cleaned.endswith("-"):
        cleaned = "-" + cleaned[:-1]

    has_dot = "." in cleaned
    has_comma = "," in cleaned
    if has_dot and has_comma:
        decimal_sep = "." if cleaned.rfind(".") > cleaned.rfind(",") else ","
        thousand_sep = "," if decimal_sep == "." else "."
        cleaned = cleaned.replace(thousand_sep, "").replace(decimal_sep, ".")
    elif has_dot or has_comma:
        sep = "." if has_dot else ","
        head, _, tail = cleaned.rpartition(sep)
        if len(tail) == 3 and 1 <= len(head) <= 3:
            cleaned = cleaned.replace(sep, "")
        else:
            cleaned = cleaned.replace(sep, ".")

    try:
        return float(cleaned)
    except ValueError:
        return None


def expand_year(token: str) -> int:
    year = int(token)
    return year + 2000 if len(token) <= 2 else year


def parse_date(value) -> Optional[dt.date]:
    if value is None or value == "":
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value

    text = TIME_SUFFIX.sub("", str(value).strip())
    tokens = TOKENS.findall(text)
    words = [t for t in tokens if t.isalpha()]
    numbers = [t for t in tokens if t.isdigit()]

    try:
        if words:
            month = MONTH_NUMBERS.get(words[0][:3].upper())
            if month is None or len(numbers) != 2:
                return None
            year_index = next((i for i, n in enumerate(numbers) if len(n) == 4), 1)
            year = expand_year(numbers[year_index])
            day = int(numbers[1 - year_index])
            return dt.date(year, month, day)

        if len(numbers) != 3:
            return None
        first, second, third = numbers
        if len(first) == 4:
            return dt.date(int(first), int(second), int(third))
        day, month = int(first), int(second)
        if month > 12 and day <= 12:
            day, month = month, day
        return dt.date(expand_year(third), month, day)
    except ValueError:
        return None


class Receipt(BaseModel):
    company: Optional[str] = Field(None, description="Business name as printed")
    date: Optional[dt.date] = Field(None, description="Transaction date, YYYY-MM-DD")
    address: Optional[str] = Field(None, description="Seller address as printed")
    total: Optional[float] = Field(None, description="Amount paid by the customer")
    answer: Optional[str] = Field(None, description="Answer to the user question, if any")
    evidence: Optional[str] = Field(None, description="Receipt text supporting the answer")

    @field_validator("total", mode="before")
    @classmethod
    def normalize_total(cls, value):
        if is_missing(value):
            return None
        amount = parse_amount(value)
        if amount is None:
            raise ValueError(f"unparseable total: {value!r}")
        return amount

    @field_validator("date", mode="before")
    @classmethod
    def normalize_date(cls, value):
        if is_missing(value):
            return None
        parsed = parse_date(value)
        if parsed is None:
            raise ValueError(f"unparseable date: {value!r}")
        return parsed

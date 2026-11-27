from datetime import date

import pytest
from pydantic import ValidationError

from app.extraction.prompts import build_prompt
from app.extraction.schema import Receipt, parse_amount, parse_date

SROIE_SAMPLE_LABELS = [
    ("11/01/2018", "21.20"),
    ("18-01-2018", "41.95"),
    ("14/JUN/2017", "165.00"),
    ("30/07/2017", "20.21"),
    ("02/12/2017", "8.70"),
]


def test_amounts():
    assert parse_amount("12,50 TL") == 12.5
    assert parse_amount("12.50") == 12.5
    assert parse_amount("1.250,00") == 1250.0
    assert parse_amount("1,250.00") == 1250.0
    assert parse_amount("*1.600,17") == 1600.17
    assert parse_amount("TRY3.249,00") == 3249.0
    assert parse_amount("1,637.95") == 1637.95
    assert parse_amount("abc") is None
    assert parse_amount(None) is None
    assert parse_amount(7) == 7.0


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("26.11.2026", date(2026, 11, 26)),
        ("26/11/2026", date(2026, 11, 26)),
        ("2026-11-26", date(2026, 11, 26)),
        ("2026/11/27", date(2026, 11, 27)),
        ("05-11-2026", date(2026, 11, 5)),
        ("06/11/26", date(2026, 11, 6)),
        ("14/JUN/2017", date(2017, 6, 14)),
        ("14 JUN 2017", date(2017, 6, 14)),
        ("JAN 25, 2018", date(2018, 1, 25)),
        ("June 14, 2017", date(2017, 6, 14)),
        ("4/22/2018", date(2018, 4, 22)),
        ("27.11.2026 17:03", date(2026, 11, 27)),
        ("2026-11-27T10:00:00", date(2026, 11, 27)),
    ],
)
def test_date_formats(raw, expected):
    assert parse_date(raw) == expected


@pytest.mark.parametrize("raw", ["not a date", "2026-13-45", "31/02/2026", "12/2026"])
def test_unparseable_dates_return_none(raw):
    assert parse_date(raw) is None


def test_real_sroie_labels_are_parsed():
    for raw_date, raw_total in SROIE_SAMPLE_LABELS:
        assert parse_date(raw_date) is not None
        assert parse_amount(raw_total) is not None


def test_invalid_values_raise_instead_of_becoming_none():
    with pytest.raises(ValidationError):
        Receipt.model_validate({"company": "A", "date": "2026-13-45"})
    with pytest.raises(ValidationError):
        Receipt.model_validate({"company": "A", "total": "abc"})


def test_negative_amounts_keep_the_minus_sign():
    assert parse_amount("-90,00") == -90.0
    assert parse_amount("*-90,00") == -90.0
    assert parse_amount("90,00-") == -90.0
    assert "negative" in build_prompt()


def test_negative_totals_from_rules_examples():
    assert parse_amount("-6.42") == -6.42
    assert parse_amount("-5.09") == -5.09
    assert "sale date" in build_prompt()

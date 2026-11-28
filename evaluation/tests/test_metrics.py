import json

from evaluation import evaluate
from evaluation.metrics import (
    compare_receipt, contains_words, field_match, normalize_text, score, similarity, wilson_interval,
)

GOLD = {
    "id": "T1",
    "company": "STARBUCKS COFFEE SHAYA KAHVE SAN VE TİC. A.Ş.",
    "company_aliases": ["STARBUCKS COFFEE"],
    "address": "ATEŞEHİR MAH. 12/A İSTANBUL",
    "date": "2026-11-23",
    "total": "1600.17",
}


def test_normalize_turkish_and_punctuation():
    assert normalize_text("İstanbul Şişli, Çiğdem-Ğ.") == "ISTANBUL SISLI CIGDEMG"
    assert normalize_text("ışık") == "ISIK"
    assert normalize_text("a   b\n c") == "A B C"
    assert normalize_text(None) == ""


def test_total_numeric_equality():
    assert field_match("total", GOLD, {"total": 1600.17})
    assert field_match("total", GOLD, {"total": "1600.170"})
    assert not field_match("total", GOLD, {"total": 1600.71})
    assert not field_match("total", GOLD, {"total": None})
    assert field_match("total", {"total": "-6.42"}, {"total": -6.42})


def test_date_exact():
    assert field_match("date", GOLD, {"date": "2026-11-23"})
    assert not field_match("date", GOLD, {"date": "2026-11-22"})
    assert not field_match("date", GOLD, {"date": "23/11/2026"})  # must already be YYYY-MM-DD


def test_null_gold_date():
    gold = {"date": None}
    assert field_match("date", gold, {"date": None})
    assert not field_match("date", gold, {"date": "2026-01-01"})


def test_company_alias_accepted():
    assert field_match("company", GOLD, {"company": "Starbucks Coffee"})
    assert field_match("company", GOLD, {"company": "starbucks coffee shaya kahve san ve tic a s"})
    assert not field_match("company", GOLD, {"company": "MIGROS TICARET A.S."})


def test_company_contains_whole_words_v12():
    gold = {"company": "SECRET RECIPE RESTAURANT", "company_aliases": []}
    pred = "SECRET RECIPE RESTAURANT SECRET RECIPE MANUFACTURING SDN BHD"
    assert similarity(gold["company"], pred) < 0.90
    assert field_match("company", gold, {"company": pred})
    assert field_match("company", {"company": "DEWINA HOST SDN BHD"},
                       {"company": "BURGER KING DEWINA HOST SDN BHD"})
    assert not field_match("company", {"company": "AEON"}, {"company": "AEONIX"})
    assert contains_words("AEON CO. (M) BHD", "AEON")
    assert not contains_words("ANYTHING", "")
    assert not field_match("company", gold, {"company": "MIGROS TICARET A.S."})


def test_address_threshold_boundary():
    gold = {"address": "A" * 10}
    assert similarity("A" * 10, "A" * 9 + "B") == 0.9  # exactly at the threshold counts as correct
    assert field_match("address", gold, {"address": "A" * 9 + "B"})
    assert not field_match("address", gold, {"address": "A" * 8 + "BB"})


def test_score_counts_and_f1():
    golds = [GOLD, {**GOLD, "id": "T2"}]
    good = {"company": "STARBUCKS COFFEE", "address": GOLD["address"], "date": "2026-11-23", "total": 1600.17}
    bad_total = {**good, "total": 5.0}
    null_date = {**good, "date": None}
    s = score(golds, [good, bad_total])
    assert s["fields"]["total"]["correct"] == 1
    assert s["fields"]["company"]["accuracy"] == 1.0
    assert s["all_correct"]["correct"] == 1
    # total: 1 TP, 1 FP, 1 FN -> P = R = F1 = 0.5
    assert s["fields"]["total"]["f1"] == 0.5

    s = score(golds, [good, null_date])
    # missing prediction: FN but not FP -> precision 1.0, recall 0.5
    assert s["fields"]["date"]["precision"] == 1.0
    assert s["fields"]["date"]["recall"] == 0.5


def test_wilson_interval_sanity():
    lo, hi = wilson_interval(14, 17)
    assert 0.55 < lo < 0.60 and 0.93 < hi < 0.96
    assert wilson_interval(0, 0) == (0.0, 0.0)


def test_end_to_end_gold_as_prediction_is_perfect(tmp_path):
    """Feeding the labels back as predictions must give 100% on every real set."""
    for set_name in evaluate.SETS:
        golds = evaluate.load_gold(set_name)
        pred_file = tmp_path / f"{set_name}.jsonl"
        pred_file.write_text(
            "\n".join(json.dumps({k: g[k] for k in ("id", "company", "address", "date", "total")},
                                 ensure_ascii=False) for g in golds),
            encoding="utf-8",
        )
        s = score(golds, evaluate.align(golds, evaluate.load_predictions(pred_file), "gold"))
        assert s["all_correct"]["correct"] == len(golds), set_name
        assert s["micro"]["f1"] == 1.0


def test_missing_and_error_predictions_count_as_wrong(tmp_path, capsys):
    golds = [GOLD, {**GOLD, "id": "T2"}]
    preds = evaluate.align(golds, {"T1": {"id": "T1", "company": "X", "error": "timeout"}}, "m")
    assert all(not v for v in compare_receipt(golds[0], preds[0]).values())
    assert all(not v for v in compare_receipt(golds[1], preds[1]).values())

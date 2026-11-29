from evaluation.qa import answer_correct, first_number, load_questions, score_qa


def q(kind, accepted, answer=None):
    return {"qid": "Q", "receipt_id": "TR", "question": "?", "answer_type": kind,
            "accepted": accepted, "answer": answer}


def test_first_number_parsing():
    assert first_number("77,27 TL") == 77.27
    assert first_number("KDV tutarı 15.84.") == 15.84
    assert first_number("Toplam 1.600,17 TL, KDV 100") == 1600.17
    assert first_number("yok") is None
    assert first_number(45.45) == 45.45


def test_number_questions():
    n = q("number", [77.27])
    assert answer_correct(n, "77,27")
    assert answer_correct(n, "KDV tutarı 77,27 TL'dir.")
    assert answer_correct(n, 77.27)
    assert not answer_correct(n, "850,00")
    assert not answer_correct(n, None)
    assert not answer_correct(n, "bilmiyorum")


def test_text_questions_whole_words():
    t = q("text", ["nakit", "cash"])
    assert answer_correct(t, "Nakit")
    assert answer_correct(t, "Ödeme nakit yapılmış.")
    assert not answer_correct(t, "Kart")
    assert not answer_correct(q("text", ["TEB"]), "TEBLIGAT")
    assert answer_correct(q("text", ["İş Bankası", "IS BANKASI"]), "İŞ BANKASI")


def test_none_questions_reward_empty_answer():
    n = q("none", [])
    assert answer_correct(n, None)
    assert answer_correct(n, "")
    assert answer_correct(n, "null")
    assert not answer_correct(n, "Ahmet")


def test_gold_answers_score_full_on_real_set():
    questions = load_questions()
    assert len(questions) == 24
    preds = {x["qid"]: {"qid": x["qid"], "answer": x["answer"]} for x in questions}
    s = score_qa(questions, preds)
    assert s["answerable"] == [20, 20]
    assert s["unanswerable"] == [4, 4]


def test_errors_and_missing_count_as_wrong():
    questions = load_questions()[:2]
    preds = {questions[0]["qid"]: {"qid": "x", "answer": questions[0]["answer"], "error": "503"}}
    s = score_qa(questions, preds)
    assert s["answerable"] == [0, 2]
    assert s["errors"] == 2

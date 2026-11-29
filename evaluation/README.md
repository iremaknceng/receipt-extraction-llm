# Evaluation – Owner: (6) Zeynep Dilara Köse

Compares each pipeline's output with the ground truth and produces the results table.
Comparison rules: [`data/etiketleme_kurallari.md`](../data/etiketleme_kurallari.md), section 2 (v1.2).
Standard library only for scoring; `run_predictions.py` additionally needs `python-dotenv` and the app code.

## Files

| File | What it does |
|---|---|
| `metrics.py` | Normalisation, per-field comparison rules, accuracy, precision/recall/F1, Wilson 95% CI |
| `evaluate.py` | Reads predictions of one or more methods, writes the results table and error list |
| `run_predictions.py` | Runs the OCR+LLM or VLM pipeline over a test set and saves predictions + latency |
| `qa.py` | Scores the question-answering set (`data/qa/questions.jsonl`), raw counts |
| `run_qa_predictions.py` | Asks the 24 questions to the OCR+LLM or VLM pipeline |
| `tests/` | `python -m pytest evaluation` |
| `predictions/` | Saved predictions (`<method>_<set>.jsonl`) |
| `results/<set>/` | `results_table.md`, `results_table.csv`, `per_receipt.csv`, `errors.md` |

## Usage (from the repository root)

```bash
# 1. Run each method on the same set (SROIE images must be downloaded, see data/README.md)
python -m evaluation.run_predictions --method ocr --set sroie-subset100
python -m evaluation.run_predictions --method vlm --set sroie-subset100
#    add --resume to continue after an API error without repeating finished receipts

# 2. Score and compare
python -m evaluation.evaluate --set sroie-subset100 \
  --pred "OCR+LLM=evaluation/predictions/ocr_sroie-subset100.jsonl" \
  --pred "VLM=evaluation/predictions/vlm_sroie-subset100.jsonl"
```

Sets: `sroie-subset100` (main result, 100 receipts), `sroie-test` (347), `turkish-test` (17, extra observation, report raw counts),
`turkish-dev` (5, only for tuning prompts, never in the final table).

## Question answering (24 questions)

```bash
python -m evaluation.run_qa_predictions --method ocr
python -m evaluation.run_qa_predictions --method vlm      # add --resume to retry failed questions
python -m evaluation.qa --pred "OCR+LLM=evaluation/predictions/qa_ocr.jsonl" --pred "VLM=evaluation/predictions/qa_vlm.jsonl"
```

Rules (`data/qa/README.md`): `number` = first number in the answer equals an accepted value; `text` = an accepted answer appears as whole words;
`none` = answer is empty/null (hallucination check). Reported as raw counts, e.g. "17 of 20 answerable, 3 of 4 unanswerable".

## Prediction file format

One JSON object per line: `id`, `company`, `address`, `date` (YYYY-MM-DD), `total`, optional `latency_s` and `error`.
A receipt with no prediction, or with `error`, counts as all four fields wrong.

## Metrics

- **Correct** per field: `date` exact match, `total` equal as number, `company` and `address` similarity ≥ 0.90
  (`difflib.SequenceMatcher` on normalised text; `company` also accepts `company_aliases`; for `company` a prediction is also correct if the label or an alias appears in it as whole words, v1.2). Threshold is fixed and must not change after measuring.
- **Accuracy** per field = correct / receipts. **All 4 fields correct** = receipts where every field is correct.
- **Precision / recall / F1** per field, with: TP = gold present and prediction present and correct; FP = prediction present and wrong;
  FN = gold present and not correct (wrong or missing). **Micro F1** pools all four fields.
- **95% Wilson interval** for accuracy, because the Turkish set is small.
- **Paired comparison**: per field, how many receipts only one method gets right.
- Latency mean/median come from `latency_s` in the prediction files.

## Rules to keep the numbers honest

- Every number in the report must come from a run of these scripts on the final prediction files (assignment rule R6).
- Tune prompts and code only on `dev` receipts; run `test` sets once at the end.
- Use `errors.md` to pick at least one failure example for the Limitations section.

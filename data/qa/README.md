# Question answering test set

Owner: Person 5 (Data Engineer). Scoring: Person 6 (Evaluation Engineer).

Topic 4 asks for "image + question → structured answer". This set measures the question-answering part.

- **24 questions on 14 Turkish test receipts** (`split = test` in `data/turkish/labels.jsonl`). Dev receipts are not used.
- **20 answerable questions**: only facts printed clearly on the receipt (tax amount, payment method, bank, item price, time, receipt number, item count).
- **4 unanswerable questions** (`answer_type = none`, `answer = null`): the information is not on the receipt. A correct system answers null instead of inventing a value (hallucination check).
- Questions were drafted with AI assistance (Claude) from the receipt photos and checked by Person 5 against each photo.

## Format (`questions.jsonl`, one question per line)

| Field | Meaning |
|---|---|
| `qid` | Question id (Q01–Q24) |
| `receipt_id` | Receipt in `data/turkish/images/` |
| `question` | Question in Turkish, as a user would ask it |
| `answer_type` | `number`, `text` or `none` |
| `answer` | Expected answer (`null` for `none`) |
| `accepted` | All accepted answers (e.g. `["TEB", "Türk Ekonomi Bankası"]`) |
| `evidence` | The receipt text the answer comes from |

## Suggested scoring rule (to be fixed before measuring)

- `number`: the first number in the model's answer, parsed like `total` (e.g. `77,27` → 77.27), equals one of `accepted`.
- `text`: after the same normalisation as `company` (upper case, Turkish letters simplified, punctuation removed), one of `accepted` appears in the answer as whole words.
- `none`: the model's answer is empty / null.

Report the result as raw counts (e.g. "17 of 20 answerable, 3 of 4 unanswerable"), because the set is small.

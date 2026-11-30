# Results: turkish-test (n = 17)

Models: OCR+LLM = gemini/gemini-3.5-flash-lite; VLM = gemini/gemini-3.5-flash-lite

| Metric | OCR+LLM | VLM |
|---|---|---|
| company accuracy | 70.6% (12/17) | 94.1% (16/17) |
| address accuracy | 58.8% (10/17) | 88.2% (15/17) |
| date accuracy | 82.4% (14/17) | 94.1% (16/17) |
| total accuracy | 94.1% (16/17) | 100.0% (17/17) |
| mean field accuracy | 76.5% | 94.1% |
| all 4 fields correct | 35.3% (6/17) | 76.5% (13/17) |
| company F1 | 0.727 | 0.941 |
| address F1 | 0.588 | 0.882 |
| date F1 | 0.824 | 0.941 |
| total F1 | 0.941 | 1.000 |
| micro F1 (all fields) | 0.770 | 0.941 |
| latency mean / median (s) | 4.53 / 4.17 | 2.02 / 1.45 |


## Confidence intervals

| Field (accuracy, 95% Wilson CI) | OCR+LLM | VLM |
|---|---|---|
| company | 46.9% – 86.7% | 73.0% – 99.0% |
| address | 36.0% – 78.4% | 65.7% – 96.7% |
| date | 59.0% – 93.8% | 73.0% – 99.0% |
| total | 73.0% – 99.0% | 81.6% – 100.0% |


## Paired comparison: OCR+LLM vs VLM

| Field | Both correct | Only OCR+LLM | Only VLM | Both wrong |
|---|---|---|---|---|
| company | 12 | 0 | 4 | 1 |
| address | 9 | 1 | 6 | 1 |
| date | 13 | 1 | 3 | 0 |
| total | 16 | 0 | 1 | 0 |


## By difficulty

| Difficulty (all 4 fields correct) | OCR+LLM | VLM |
|---|---|---|
| hard | 1/5 | 4/5 |
| normal | 5/11 | 8/11 |
| trap | 0/1 | 1/1 |

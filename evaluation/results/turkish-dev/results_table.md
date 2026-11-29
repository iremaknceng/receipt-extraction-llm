# Results: turkish-dev (n = 5)

Models: OCR+LLM = gemini/gemini-3.5-flash-lite; VLM = gemini/gemini-3.5-flash-lite

| Metric | OCR+LLM | VLM |
|---|---|---|
| company accuracy | 80.0% (4/5) | 100.0% (5/5) |
| address accuracy | 100.0% (5/5) | 100.0% (5/5) |
| date accuracy | 100.0% (5/5) | 100.0% (5/5) |
| total accuracy | 100.0% (5/5) | 100.0% (5/5) |
| mean field accuracy | 95.0% | 100.0% |
| all 4 fields correct | 80.0% (4/5) | 100.0% (5/5) |
| company F1 | 0.889 | 1.000 |
| address F1 | 1.000 | 1.000 |
| date F1 | 1.000 | 1.000 |
| total F1 | 1.000 | 1.000 |
| micro F1 (all fields) | 0.974 | 1.000 |
| latency mean / median (s) | 6.86 / 6.43 | 1.97 / 2.02 |


## Confidence intervals

| Field (accuracy, 95% Wilson CI) | OCR+LLM | VLM |
|---|---|---|
| company | 37.6% – 96.4% | 56.6% – 100.0% |
| address | 56.6% – 100.0% | 56.6% – 100.0% |
| date | 56.6% – 100.0% | 56.6% – 100.0% |
| total | 56.6% – 100.0% | 56.6% – 100.0% |


## Paired comparison: OCR+LLM vs VLM

| Field | Both correct | Only OCR+LLM | Only VLM | Both wrong |
|---|---|---|---|---|
| company | 4 | 0 | 1 | 0 |
| address | 5 | 0 | 0 | 0 |
| date | 5 | 0 | 0 | 0 |
| total | 5 | 0 | 0 | 0 |


## By difficulty

| Difficulty (all 4 fields correct) | OCR+LLM | VLM |
|---|---|---|
| hard | 1/2 | 2/2 |
| normal | 2/2 | 2/2 |
| trap | 1/1 | 1/1 |

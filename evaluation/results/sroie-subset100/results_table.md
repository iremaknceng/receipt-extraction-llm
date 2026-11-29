# Results: sroie-subset100 (n = 100)

Models: OCR+LLM = gemini/gemini-3.5-flash-lite; VLM = gemini/gemini-3.5-flash-lite

| Metric | OCR+LLM | VLM |
|---|---|---|
| company accuracy | 78.0% (78/100) | 98.0% (98/100) |
| address accuracy | 73.0% (73/100) | 92.0% (92/100) |
| date accuracy | 89.0% (89/100) | 99.0% (99/100) |
| total accuracy | 93.0% (93/100) | 97.0% (97/100) |
| mean field accuracy | 83.2% | 96.5% |
| all 4 fields correct | 59.0% (59/100) | 87.0% (87/100) |
| company F1 | 0.796 | 0.990 |
| address F1 | 0.730 | 0.920 |
| date F1 | 0.904 | 0.990 |
| total F1 | 0.930 | 0.970 |
| micro F1 (all fields) | 0.840 | 0.967 |
| latency mean / median (s) | 5.47 / 4.31 | 2.64 / 2.37 |


## Confidence intervals

| Field (accuracy, 95% Wilson CI) | OCR+LLM | VLM |
|---|---|---|
| company | 68.9% – 85.0% | 93.0% – 99.4% |
| address | 63.6% – 80.7% | 85.0% – 95.9% |
| date | 81.4% – 93.7% | 94.6% – 99.8% |
| total | 86.3% – 96.6% | 91.5% – 99.0% |


## Paired comparison: OCR+LLM vs VLM

| Field | Both correct | Only OCR+LLM | Only VLM | Both wrong |
|---|---|---|---|---|
| company | 78 | 0 | 20 | 2 |
| address | 72 | 1 | 20 | 7 |
| date | 88 | 1 | 11 | 0 |
| total | 91 | 2 | 6 | 1 |

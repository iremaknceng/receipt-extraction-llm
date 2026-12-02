# 5. Implementation (data part) – Dilruba Şeker (5)

## 5.x.1 Datasets

| Set | Source | Receipts | Use |
|---|---|---|---|
| SROIE test | ICDAR 2019 SROIE [1], Kaggle mirror [9] | 347 (fixed random subset of 100, seed 42, for all methods) | Main evaluation |
| SROIE samples | SROIE **train** set | 5 | Development only (prompt tuning) |
| Turkish receipts | Phone photos collected by the team (Oct–Nov 2026) | 22: 5 dev / 17 test (random, seed 42) | Second test set, demo hard cases |
| Question answering | Written on the Turkish test receipts | 24 questions on 14 receipts | QA evaluation (`data/qa/`) |

**Why a Turkish set.** SROIE contains only English receipts from Malaysia. Our users have Turkish receipts (letters İ, Ş, Ğ;
amounts like `*1.600,17`; six date formats). 25 photos were collected and 3 rejected (customer data, no total, unreadable).
The 22 kept receipts include 7 hard ones (crumpled, folded, shadow, blue light, low resolution) and 2 traps
(two addresses; a net amount next to the total).

**No leakage.** Prompts and code were tuned only on `data/samples/` and the 5 Turkish dev receipts. Test receipts were used
only for the final run.

## 5.x.2 Labels

- Four fields: `company`, `address`, `date` (YYYY-MM-DD), `total` (e.g. `1600.17`, may be negative for refunds).
- Written rules in `data/etiketleme_kurallari.md` (v1.2), agreed with members 4 and 6 **before** any measurement:
  which lines belong to the address, which amount is the total, accepted alternative company names (`company_aliases`),
  and how answers are compared (normalisation, similarity ≥ 0.90, whole-word containment for company).
- SROIE labels were converted by `data/scripts/prepare_sroie.py`; Turkish labels were drafted with AI help and checked by
  hand against every photo (`data/scripts/make_labels.py`).
- **Quality checks** (`data/scripts/check_labels.py`): 42 warnings on 38 of the 347 SROIE receipts, each checked on the photo.
  Result: 1 label error fixed with a documented reason (`data/sroie/corrections.json`: postcode `B1750` → `81750`),
  2 negative totals confirmed (adjustment notes), 4 pairs of duplicate scans kept and documented, the rest false alarms.

## 5.x.3 Privacy

Card numbers (also masked ones), customer names and a staff name were covered with black boxes; photo metadata (location,
device) was removed; one receipt with customer company data was dropped. Owner names of sole proprietorships stay on the
photos because they are part of the legal business name, but are never used as labels. Raw SROIE images are not in the
repository (download link in `data/README.md`).

## For heading 7 (Limitations): data

- **SROIE label conventions cost points that are not model errors.** 9 of the 13 SROIE receipts where the VLM had a wrong
  field are of this kind: on 5, SROIE appends a branch name to the address (`... SELANGOR 1572-TMN BKT PANDAN`); on 2,
  SROIE leaves out a building name that the model kept; on 2, the company label is a branch name (`YHM AEON TEBRAU CITY`,
  `BHPETROL PERMAS JAYA 2`) and the model returned null. The true VLM accuracy is therefore somewhat higher than the
  measured 87/100. We did not re-score, because the rules were fixed before measuring.
- **Turkish labels:** 2 of the 4 VLM errors come from our own label choices (TR018: the model gave the legal name without the
  brand "TATLIKÖY"; TR005: the label keeps an address printed twice). The other 2 are real model errors (TR002 added the
  tax office to the address; TR006 read the faded year 2026 as 2020).
- **Small Turkish test set** (17 receipts, 24 questions): results are reported as raw counts with 95% confidence intervals.
- **Only checked SROIE labels were corrected**; the other SROIE labels may contain more errors like `B1750`.

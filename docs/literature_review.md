# 2. Literature Review

Report heading 2 (assignment R4). Written by Zuhal Çolak (8). The full references with links are in [`references.md`](references.md).

Receipt understanding is usually split into two steps: **reading** the text (OCR: text detection + recognition) and **understanding** it (key information extraction, KIE: finding fields such as company, date, address and total). The literature below follows how these two steps were first separated, then joined in one model, and finally handed to general-purpose large language and vision-language models. This is the same choice our project compares: pipeline A keeps the two steps apart (EasyOCR → Gemini as a text-only LLM), pipeline B joins them (the image goes straight to Gemini as a VLM).

## 2.1 Sources

**[1] Huang et al., 2019 – ICDAR 2019 Competition on Scanned Receipt OCR and Information Extraction (SROIE).**
The organisers define three tasks on scanned receipts – text localisation, OCR, and key information extraction – and release a new dataset of 1,000 receipt images with annotations, together with the evaluation protocol and an analysis of the submitted methods.
*Relation to our work:* SROIE is our main test set (`sroie-subset100`, 100 receipts from the SROIE test set), and its key-information task uses the same four fields that both of our pipelines return: company, date, address and total. SROIE contains English receipts from Malaysia; this is why we added our own Turkish receipts as a second test set.

**[2] Baek et al., 2019 – Character Region Awareness for Text Detection (CRAFT), CVPR 2019.**
CRAFT detects text by predicting each character region and the affinity between neighbouring characters, instead of whole-word boxes. This makes it flexible for arbitrarily oriented, curved or deformed text.
*Relation to our work:* EasyOCR, the OCR engine in pipeline A, uses CRAFT for text detection (EasyOCR README). Crumpled, folded and tilted receipts are the "deformed text" case that CRAFT targets; our OCR pipeline adds its own preprocessing (contrast, denoising, skew correction) and line ordering on top of the detected boxes.

**[3] Xu et al., 2020 – LayoutLM: Pre-training of Text and Layout for Document Image Understanding, KDD 2020.**
LayoutLM is a Transformer pre-trained jointly on the text and the 2-D position (layout) of words in scanned documents, with optional image features. It improved the state of the art on form understanding, receipt understanding and document classification.
*Relation to our work:* LayoutLM represents the classical "OCR + fine-tuned layout model" approach. It needs OCR boxes and labelled training data for each document type. We list it as an alternative and did not choose it, because our team has only 22 labelled Turkish receipts – not enough to fine-tune – and an instruction-following LLM needs no training data (see heading 3, Alternative Methods).

**[4] Kim et al., 2022 – OCR-free Document Understanding Transformer (Donut), ECCV 2022.**
Donut reads the document image directly with a Transformer encoder–decoder and outputs structured text, without a separate OCR engine. The authors name three problems of OCR-based pipelines: the computational cost of OCR, the inflexibility of OCR models for other languages or document types, and OCR errors that propagate into the next step.
*Relation to our work:* This is the argument behind our pipeline B (VLM). Our own results show the error-propagation problem in pipeline A: on the Turkish test set, OCR misreadings such as `A.$` for `A.Ş.` and `GÖK TÜPK` for `GÖKTÜRK` (receipt TR019) reach the LLM and end up in the extracted fields, and the OCR+LLM pipeline gets all four fields right on 6 of 17 receipts against 13 of 17 for the VLM (`evaluation/results/turkish-test/`).

**[5] Liu et al., 2023 – OCRBench: On the Hidden Mystery of OCR in Large Multimodal Models.**
The authors evaluate large multimodal models such as GPT-4V and Gemini on text-related visual tasks, including key information extraction and document question answering, and release the OCRBench benchmark (29 datasets). They find clear weaknesses, among others on multilingual text and handwritten text.
*Relation to our work:* It supports our choice of a VLM, but also warns that results on English benchmarks may not hold for other languages. This is why we did not rely on SROIE alone and measured both pipelines on Turkish receipts (Turkish letters such as İ, Ş, Ğ), reporting raw counts and 95% confidence intervals because the set is small.

**[6] Perot et al., 2023 – LMDX: Language Model-based Document Information Extraction and Localization.**
LMDX reframes document information extraction as a task for a large language model. The authors name two obstacles for LLMs on visually rich documents – the missing layout encoding and the missing grounding of the answer in the document – and add both to the prompt and the output. They apply the method to PaLM 2-S and Gemini Pro on the VRDU and CORD benchmarks.
*Relation to our work:* Our pipeline A is a simpler form of this idea: the OCR lines are sorted into reading order and sent to Gemini as plain text, without coordinates. The layout loss that LMDX describes is a plausible reason why the address field is the weakest field for OCR+LLM (73/100 on SROIE, 10/17 on Turkish receipts). Adding box coordinates to the prompt, as LMDX does, is a direction for future work.

**[7] Gemini Team, Google, 2023 – Gemini: A Family of Highly Capable Multimodal Models.**
The technical report introduces the Gemini model family (Ultra, Pro and Nano sizes), with capabilities across image, audio, video and text understanding, and evaluates it on a broad range of text and multimodal benchmarks.
*Relation to our work:* Both of our pipelines use a Gemini model (`gemini-3.5-flash-lite`, Gemini API): as a text-only LLM in pipeline A and as a VLM in pipeline B. Using the same model in both pipelines means the comparison measures the effect of the input (OCR text vs. image), not the effect of a different model.

**[8] Wang et al., 2024 – Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution.**
Qwen2-VL is an open-weight vision-language model series (2B, 8B and 72B parameters). It processes images at their native resolution with a dynamic number of visual tokens. The authors report that the 72B model is comparable to leading commercial models on multimodal benchmarks.
*Relation to our work:* Qwen2-VL is the open-source alternative to the commercial Gemini API in our comparison of model choices (privacy: receipts stay on our own hardware; cost: no per-token price; effort: a GPU is needed). The VLM pipeline has an `ollama` provider stub for a self-hosted Qwen VLM (`qwen2.5vl`), not implemented yet; our measured results use Gemini only.

## 2.2 Summary

| # | Source | Approach | Uses OCR? | Needs training data for our task? | Used in our project as |
|---|---|---|---|---|---|
| 1 | SROIE (Huang et al., 2019) | Benchmark: receipt OCR + key information extraction | – | – | Main test set and the four target fields |
| 2 | CRAFT (Baek et al., 2019) | Character-level text detection | Yes (it is OCR) | No (pre-trained) | Detection model inside EasyOCR (pipeline A) |
| 3 | LayoutLM (Xu et al., 2020) | Text + layout pre-training, fine-tuned per task | Yes | Yes | Alternative, not chosen (too little labelled data) |
| 4 | Donut (Kim et al., 2022) | OCR-free image → structured text | No | Yes (fine-tuning) | Motivation for pipeline B (avoid OCR error propagation) |
| 5 | OCRBench (Liu et al., 2023) | Evaluation of multimodal LLMs on OCR tasks | No | No | Reason for a separate Turkish test set |
| 6 | LMDX (Perot et al., 2023) | OCR text + layout → LLM, with grounding | Yes | No (zero-shot possible) | Closest to pipeline A; future work (coordinates in prompt) |
| 7 | Gemini (Gemini Team, 2023) | Natively multimodal LLM | No | No | Model of both pipelines |
| 8 | Qwen2-VL (Wang et al., 2024) | Open-weight VLM | No | No | Open-source alternative (privacy, self-hosting) |

**What the literature tells us.** Specialised document models (LayoutLM, Donut) reach high accuracy but need labelled data for every document type. General-purpose LLMs and VLMs (LMDX, Gemini, Qwen2-VL) can extract fields with only a prompt, which fits a small team with 22 labelled Turkish receipts. The open question for our users – people with Turkish receipts – is whether reading the image directly (VLM) is better than reading OCR text (OCR+LLM). Donut and LMDX give opposite reasons (OCR errors vs. missing layout), OCRBench warns about other languages, so we measured both on the same receipts.

## 2.3 Verification

Every source above was checked to exist and to say what we write about it: the title, authors, year, venue and abstract were read on arXiv (arXiv API query on 2026-11-30, IDs in `references.md`). The EasyOCR → CRAFT link was checked in the EasyOCR README on GitHub on the same date. No number in this section comes from a paper; the numbers about our pipelines come from `evaluation/results/`.

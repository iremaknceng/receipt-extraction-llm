# 9. References

Report heading 9, first part (the AI Usage Statement, second part, is [`ai_usage.md`](ai_usage.md)). Collected and checked by Zuhal Çolak (8).

Every academic source was checked on arXiv on 2026-11-30 (title, authors, year, venue and abstract read; arXiv API query by ID). The "checked" column must be ticked by a person who opened the link before submission (assignment Section 7: verify every reference).

## Academic sources (literature review, heading 2)

| # | Reference | Link | Checked |
|---|---|---|---|
| 1 | Z. Huang, K. Chen, J. He, X. Bai, D. Karatzas, S. Lu, C. V. Jawahar. *ICDAR2019 Competition on Scanned Receipt OCR and Information Extraction.* Proc. International Conference on Document Analysis and Recognition (ICDAR), 2019. | [arXiv:2103.10213](https://arxiv.org/abs/2103.10213) | ☐ |
| 2 | Y. Baek, B. Lee, D. Han, S. Yun, H. Lee. *Character Region Awareness for Text Detection.* Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 2019. | [arXiv:1904.01941](https://arxiv.org/abs/1904.01941) | ☐ |
| 3 | Y. Xu, M. Li, L. Cui, S. Huang, F. Wei, M. Zhou. *LayoutLM: Pre-training of Text and Layout for Document Image Understanding.* Proc. ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD), 2020. | [arXiv:1912.13318](https://arxiv.org/abs/1912.13318) | ☐ |
| 4 | G. Kim, T. Hong, M. Yim, J. Nam, J. Park, J. Yim, W. Hwang, S. Yun, D. Han, S. Park. *OCR-free Document Understanding Transformer.* Proc. European Conference on Computer Vision (ECCV), 2022. | [arXiv:2111.15664](https://arxiv.org/abs/2111.15664) | ☐ |
| 5 | Y. Liu, Z. Li, M. Huang, B. Yang, W. Yu, et al. *OCRBench: On the Hidden Mystery of OCR in Large Multimodal Models.* arXiv preprint arXiv:2305.07895, 2023. | [arXiv:2305.07895](https://arxiv.org/abs/2305.07895) | ☐ |
| 6 | V. Perot, K. Kang, F. Luisier, G. Su, X. Sun, et al. *LMDX: Language Model-based Document Information Extraction and Localization.* arXiv preprint arXiv:2309.10952, 2023. | [arXiv:2309.10952](https://arxiv.org/abs/2309.10952) | ☐ |
| 7 | Gemini Team, Google. *Gemini: A Family of Highly Capable Multimodal Models.* arXiv preprint arXiv:2312.11805, 2023. | [arXiv:2312.11805](https://arxiv.org/abs/2312.11805) | ☐ |
| 8 | P. Wang, S. Bai, S. Tan, S. Wang, Z. Fan, et al. *Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution.* arXiv preprint arXiv:2409.12191, 2024. | [arXiv:2409.12191](https://arxiv.org/abs/2409.12191) | ☐ |

Notes for the person who ticks the boxes:
- [1]: the arXiv version was posted in 2021; the competition and paper are from ICDAR 2019.
- [5]: the arXiv record has no journal reference, so it is cited as a preprint.
- [6], [7], [8] are cited as arXiv preprints for the same reason.
- [1], [2], [3], [4] list all authors as on arXiv (checked); the others use "et al.".

## Datasets, software and services

| # | Reference | Link |
|---|---|---|
| 9 | SROIE 2019 dataset, Kaggle mirror `urbikn/sroie-datasetv2` (downloaded 2026-11-27, see `data/README.md`). | [kaggle.com/datasets/urbikn/sroie-datasetv2](https://www.kaggle.com/datasets/urbikn/sroie-datasetv2) |
| 10 | JaidedAI. *EasyOCR* (detection: CRAFT [2]; recognition: CRNN). | [github.com/JaidedAI/EasyOCR](https://github.com/JaidedAI/EasyOCR) |
| 11 | Google. *Gemini API pricing* (gemini-3.5-flash-lite, paid tier: $0.30 per 1M input tokens, $2.50 per 1M output tokens; checked 2026-11-30). Used for the cost figures in headings 5 and 6. | [ai.google.dev/gemini-api/docs/pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| 12 | Google. *Google Gen AI SDK for Python* (`google-genai`). | [github.com/googleapis/python-genai](https://github.com/googleapis/python-genai) |
| 13 | *Gradio* (user interface). | [gradio.app](https://www.gradio.app) |
| 14 | *FastAPI* (backend). | [fastapi.tiangolo.com](https://fastapi.tiangolo.com) |

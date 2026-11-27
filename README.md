# Receipt Extraction with LLMs

**SWE015 Final Project – Topic 4: Multimodal LLM Application**

Upload a photo of a receipt and get its key fields back as structured JSON. You can also ask questions about it, such as "What is the total?". The system compares two approaches side by side:

| Pipeline | How it works |
|---|---|
| **A. OCR + LLM** | Image preprocessing → OCR (Tesseract / EasyOCR / PaddleOCR) → LLM extracts fields from the OCR text |
| **B. VLM** | The image goes straight to a vision-language model (e.g. Gemini / GPT-4o / Qwen2-VL) |

Both pipelines return the same schema:

```json
{
  "merchant": "Migros",
  "date": "2026-11-27",
  "address": "Atatürk Cad. No:1, İstanbul",
  "total": 123.50
}
```

---

## Setup

Requires Python 3.10+.

```bash
git clone https://github.com/iremaknceng/receipt-extraction-llm.git
cd receipt-extraction-llm

python -m venv venv
# Windows:     venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env      # Windows: copy .env.example .env
# then open .env and paste your own API key(s)
```

## Run

```bash
python run.py
```

The API then runs at http://127.0.0.1:8000. You can try the endpoints at http://127.0.0.1:8000/docs.

---

## Project structure

```
receipt-extraction-llm/
├── run.py                  # single run command                        (1)
├── app/
│   ├── main.py             # FastAPI backend, joins both pipelines     (1)
│   ├── ocr_pipeline/       # preprocessing + OCR                       (2)
│   ├── vlm_pipeline/       # vision-language model + prompts           (3)
│   └── extraction/         # JSON schema, Pydantic validation, retry  (4)
├── ui/                     # Gradio / Streamlit interface              (7)
├── data/                   # dataset, test set, ground truth           (5)
├── evaluation/             # accuracy / F1 scripts, results table     (6)
├── benchmark/              # latency, cost, manual-entry time          (8)
└── docs/                   # architecture diagram, report, slides
```

## Team

| # | Name | Role | Owns |
|---|------|------|------|
| 1 | İrem Akıncı | Team Leader / Integration Engineer | `app/main.py`, `run.py`, README |
| 2 | Furkan Canik | OCR Pipeline Engineer | `app/ocr_pipeline/` |
| 3 | Tuğba Gül | VLM Engineer | `app/vlm_pipeline/` |
| 4 | Zeynep Azra Günden | Extraction & Schema Engineer | `app/extraction/` |
| 5 | Dilruba Şeker | Data Engineer | `data/` |
| 6 | Zeynep Dilara Köse | Evaluation Engineer | `evaluation/` |
| 7 | Hümeyra Koçtemiz | Frontend / UI Developer | `ui/` |
| 8 | Zuhal Çolak | Benchmark & Research Engineer | `benchmark/` |

## Rules for the team

1. **Never commit API keys.** Keep them in `.env`. Git ignores that file. Only `.env.example` goes in the repo, with empty values.
2. **Work in your own folder.** That way we don't overwrite each other's code.
3. **Pull before you push.** In GitHub Desktop, click *Fetch origin* / *Pull* before you start work.
4. **New library?** Add it to `requirements.txt` in the same commit.
5. **No large files.** Model weights and big datasets go on Hugging Face Hub / Google Drive. Put the link in `data/README.md`.
6. **No personal data.** Mask names, card numbers and phone numbers on receipts before uploading them.

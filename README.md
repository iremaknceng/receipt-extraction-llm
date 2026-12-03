# Receipt Extraction with LLMs

**SWE015 Final Project – Topic 4: Multimodal LLM Application**

Upload a photo of a receipt and get its key fields (company, date, address, total) back as structured JSON. You can also ask a free question about it, such as "What is the total?" or "How much VAT is included?". The app runs two methods on the same image and shows them side by side:

| Pipeline | How it works |
|---|---|
| **A. OCR + LLM** | OpenCV preprocessing (grayscale, upscaling, CLAHE contrast, denoising, skew correction) → **EasyOCR** (en + tr, local CPU) reads the text → **Gemini** extracts the fields from the text |
| **B. VLM** | The image goes straight to **Gemini** (vision-language model) with the same prompt |

Both pipelines use the same model (`gemini-3.5-flash-lite`), the same prompt and the same output schema, so their results can be compared fairly. Answers are validated with Pydantic and retried once with error feedback if the JSON is invalid.

```json
{
  "company": "SOK MARKETLER T.A.S.",
  "date": "2026-11-06",
  "address": "SINANAGA MAH. ...",
  "total": 440.00
}
```

Architecture diagram and component table: [docs/architecture.md](docs/architecture.md)

---

## Setup

Requires **Python 3.10 – 3.13** and a free **Gemini API key** ([Google AI Studio](https://aistudio.google.com) → *Get API key*).

```bash
git clone https://github.com/iremaknceng/receipt-extraction-llm.git
cd receipt-extraction-llm

python -m venv venv
# Windows (Command Prompt): venv\Scripts\activate
# macOS / Linux:            source venv/bin/activate

pip install -r requirements.txt        # 5–15 min: EasyOCR installs PyTorch

cp .env.example .env                   # Windows: copy .env.example .env
# open .env and paste your key after GEMINI_API_KEY=
```

## Run

```bash
python run.py
```

This one command starts the backend and the interface and opens the interface in your browser:

- Interface: http://127.0.0.1:7860
- API docs: http://127.0.0.1:8000/docs

Press **Ctrl+C** in the terminal to stop both.

Upload a receipt (or click one of the examples), optionally type a question, and select **Analyse receipt**.

| Option | What it does |
|---|---|
| `python run.py --api-only` | Backend only (for scripts that call the API) |
| `python run.py --no-browser` | Do not open the browser |
| `python run.py --reload` | Restart the backend when code changes (development) |

> **First run:** EasyOCR downloads its model the first time pipeline A runs, so the first receipt can take 30–60 s. Later receipts take a few seconds. Before a demo, analyse one receipt once to warm up.

### Troubleshooting

| Problem | Fix |
|---|---|
| `Python was not found` (Windows) | Install Python from python.org with **Add python.exe to PATH** ticked; reopen the terminal |
| `running scripts is disabled` when activating the venv (PowerShell) | Use Command Prompt, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once |
| `The backend did not start ... port 8000` | Another copy is still running. Close it, or start with `set API_PORT=8001` (Windows) / `API_PORT=8001` (macOS/Linux) |
| Results show an API error / 503 | Check `GEMINI_API_KEY` in `.env`; 503 means the model is busy, try again |

---

## Results

Measured by the team with `gemini-3.5-flash-lite`. Every number comes from the files in [evaluation/results/](evaluation/results/) and [benchmark/results/](benchmark/results/).

| Test set | Metric | OCR + LLM | VLM |
|---|---|---|---|
| SROIE, 100 receipts | mean field accuracy | 83.2% | **96.5%** |
| | all 4 fields correct | 59/100 | **87/100** |
| | latency mean (s) | 5.47 | **2.64** |
| Turkish receipts, 17 (test) | mean field accuracy | 76.5% | **94.1%** |
| | all 4 fields correct | 6/17 | **13/17** |
| | latency mean (s) | 4.53 | **2.02** |
| Questions, 24 on 14 Turkish receipts | answerable questions correct | 17/20 | **20/20** |
| API cost per 1,000 receipts (paid tier) | Turkish test | **$0.50** | $0.74 |

**Gain:** manual entry takes 85.4 s per receipt; VLM + a human check takes 45.5 s (47% less). Details and calculations: [benchmark/results/gain.md](benchmark/results/gain.md).

### Reproduce

| What | Command | Details |
|---|---|---|
| Unit tests (no API key needed) | `python -m pytest` | |
| Field extraction and QA results | `python -m evaluation.run_predictions --method vlm --set turkish-test`, then `python -m evaluation.evaluate ...` | [evaluation/README.md](evaluation/README.md) |
| Latency, cost, gain | `python -m benchmark.latency_cost`, `python -m benchmark.gain` | [benchmark/README.md](benchmark/README.md) |
| Datasets | `python data/scripts/prepare_sroie.py` | [data/README.md](data/README.md) |

---

## Project structure

```
receipt-extraction-llm/
├── run.py                  # single run command: backend + interface    (1)
├── app/
│   ├── main.py             # FastAPI backend, joins both pipelines      (1)
│   ├── ocr_pipeline/       # OpenCV preprocessing + EasyOCR             (2)
│   ├── vlm_pipeline/       # Gemini vision call, model selection        (3)
│   └── extraction/         # schema, prompts, LLM client, retry         (4)
├── ui/                     # Gradio interface                           (7)
├── data/                   # SROIE + Turkish receipts, labels, questions (5)
├── evaluation/             # accuracy / F1 / QA scripts and results     (6)
├── benchmark/              # latency, cost, manual-entry time, gain     (8)
└── docs/                   # architecture, report sections, AI usage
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

AI tools used in this project are listed in [docs/ai_usage.md](docs/ai_usage.md).

## Rules for the team

1. **Never commit API keys.** Keep them in `.env`. Git ignores that file. Only `.env.example` goes in the repo, with empty values.
2. **Work in your own folder.** That way we don't overwrite each other's code.
3. **Pull before you push.** In GitHub Desktop, click *Fetch origin* / *Pull* before you start work.
4. **New library?** Add it to `requirements.txt` in the same commit.
5. **No large files.** Model weights and big datasets go on Hugging Face Hub / Google Drive. Put the link in `data/README.md`.
6. **No personal data.** Mask names, card numbers and phone numbers on receipts before uploading them.

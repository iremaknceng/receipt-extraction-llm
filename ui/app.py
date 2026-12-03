"""Gradio interface for receipt extraction. Owner: (7) Frontend / UI Developer

Run from the repository root: python run.py
(starts the backend and this interface together, then opens http://127.0.0.1:7860)
To start only the interface when the backend is already running: python ui/app.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so `ui`, `evaluation` and `app` import when run as a script

import gradio as gr  # noqa: E402

from ui import client, ground_truth, render  # noqa: E402

MODES = {  # label shown in the UI -> client mode
    "Compare both": "compare",
    "OCR + LLM only": "ocr_llm",
    "VLM only": "vlm",
}
SUGGESTED_QUESTIONS = {  # button label -> question put into the text box
    "Total": "What is the total?",
    "Date": "When was this receipt issued?",
    "Store": "Which store is this?",
    "Address": "What is the store's address?",
    "VAT": "How much VAT (KDV) is included?",  # not one of the 4 fields: shows free questions work
}
EXAMPLES = ground_truth.examples()  # hard and trap cases first

THEME = gr.themes.Base(
    primary_hue="blue",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("IBM Plex Sans"), "ui-sans-serif", "system-ui", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("IBM Plex Mono"), "ui-monospace", "monospace"],
    radius_size="sm",
).set(
    body_background_fill="#eef1f4",            # a cool grey "desk" the receipt lies on
    body_background_fill_dark="#0e131b",
    button_primary_background_fill="#1c2230",  # ink
    button_primary_background_fill_hover="#2f3747",
    button_primary_text_color="#ffffff",
    button_primary_background_fill_dark="#e6e9ef",
    button_primary_background_fill_hover_dark="#ffffff",
    button_primary_text_color_dark="#1c2230",
)
CSS = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")

# Gradio 6 moved `theme` and `css` from gr.Blocks() to launch().
_GRADIO_6 = int(gr.__version__.split(".")[0]) >= 6
BLOCKS_STYLE = {} if _GRADIO_6 else {"theme": THEME, "css": CSS}
LAUNCH_STYLE = {"theme": THEME, "css": CSS} if _GRADIO_6 else {}


def analyse(image_path, question, mode_label):
    if not image_path:
        raise gr.Error("Upload a receipt image first.")
    question = (question or "").strip() or None

    try:
        raw = client.analyze(image_path, question, MODES[mode_label])
    except client.BackendError as exc:
        return render.error_banner(str(exc)), "", "", None

    results = {key: render.unpack(block) for key, block in raw.items()}
    gold = ground_truth.lookup(image_path)
    return (
        render.cards(results, question),
        render.table(results, gold),
        render.ocr_text(results),
        raw,
    )


def backend_status():
    return render.header(client.health())


def clear():
    return None, "", render.placeholder(), "", "", None


with gr.Blocks(title="Receipt Extraction with LLMs", **BLOCKS_STYLE) as demo:
    header = gr.HTML(render.header(None))

    with gr.Row(equal_height=False):
        # ---------------- left: input ----------------
        with gr.Column(scale=4, min_width=320):
            image = gr.Image(
                label="1. Receipt photo",
                type="filepath",
                format="png",  # lossless; the default webp re-encoding can blur small print
                sources=["upload", "clipboard", "webcam"],
                height=420,
            )
            question = gr.Textbox(
                label="2. Question (optional)",
                placeholder="e.g. What is the total?",
                max_lines=2,
            )
            with gr.Row(elem_id="rx-suggestions"):
                for label, q in SUGGESTED_QUESTIONS.items():
                    gr.Button(label, size="sm", variant="secondary", min_width=0).click(
                        lambda q=q: q, outputs=question
                    )
            mode = gr.Radio(list(MODES), value="Compare both", label="3. Method")
            with gr.Row():
                clear_btn = gr.Button("Clear", variant="secondary")
                run_btn = gr.Button("Analyse receipt", variant="primary", elem_id="rx-run")

        # ---------------- right: results ----------------
        with gr.Column(scale=6, min_width=420):
            cards = gr.HTML(render.placeholder())
            table = gr.HTML("")
            with gr.Accordion("What the OCR read", open=False):
                ocr_box = gr.Textbox(show_label=False, lines=12, interactive=False)
            with gr.Accordion("Structured output (JSON)", open=False):
                raw_json = gr.JSON(show_label=False)

    # A gallery instead of gr.Examples so every thumbnail can carry its id and difficulty.
    examples = gr.Gallery(
        value=[(path, ground_truth.caption(path)) for path in EXAMPLES],
        label="Example receipts (hard and trap cases first). Click one to load it.",
        columns=9,
        height="auto",
        object_fit="contain",
        allow_preview=False,
        interactive=False,
    )

    def load_example(evt: gr.SelectData):
        return EXAMPLES[evt.index]

    examples.select(load_example, outputs=image)

    outputs = [cards, table, ocr_box, raw_json]
    run_btn.click(analyse, inputs=[image, question, mode], outputs=outputs)
    question.submit(analyse, inputs=[image, question, mode], outputs=outputs)
    clear_btn.click(clear, outputs=[image, question, cards, table, ocr_box, raw_json])

    demo.load(backend_status, outputs=header)
    if hasattr(gr, "Timer"):  # re-check the backend every 10 s so the pill stays honest
        gr.Timer(10).tick(backend_status, outputs=header)


if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=int(os.getenv("UI_PORT", "7860")),
        favicon_path=str(Path(__file__).parent / "favicon.svg"),
        **LAUNCH_STYLE,
    )

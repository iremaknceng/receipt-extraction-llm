import sys
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1920, 1080
FONT = "Helvetica, Arial, sans-serif"
INK = "#111827"
SUB = "#374151"
LINE = "#374151"
NEUTRAL_STROKE = "#4B5563"
ZONE_FILL = "#F8FAFC"
BLUE = "#2563EB"
BLUE_FILL = "#EAF1FD"
ORANGE = "#C2410C"
ORANGE_FILL = "#FFF3E6"

TITLE_SIZE = 32
LINE_SIZE = 24
LABEL_SIZE = 24

parts = []


def text(x, y, s, size, weight="normal", color=INK, anchor="middle"):
    parts.append(
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def rect(x, y, w, h, fill, stroke, dash=None, rx=14, sw=2.5):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{sw}"{d}/>'
    )


def box(x, y, w, h, title, lines=(), fill="#FFFFFF", stroke=NEUTRAL_STROKE):
    rect(x, y, w, h, fill, stroke)
    total = TITLE_SIZE + len(lines) * (LINE_SIZE + 10)
    ty = y + (h - total) / 2 + TITLE_SIZE * 0.85
    text(x + w / 2, ty, title, TITLE_SIZE, weight="bold")
    for i, line in enumerate(lines):
        text(x + w / 2, ty + (i + 1) * (LINE_SIZE + 10), line, LINE_SIZE, color=SUB)


def label(x, y, s, anchor="middle"):
    width = len(s) * LABEL_SIZE * 0.47 + 12
    left = {"middle": x - width / 2, "start": x - 7, "end": x - width + 7}[anchor]
    parts.append(f'<rect x="{left}" y="{y - LABEL_SIZE + 2}" width="{width}" height="{LABEL_SIZE + 8}" '
                 f'fill="#FFFFFF"/>')
    text(x, y, s, LABEL_SIZE, color=INK, anchor=anchor)


def arrow(points, dashed=False):
    d = "M " + " L ".join(f"{x} {y}" for x, y in points)
    dash = ' stroke-dasharray="12 8"' if dashed else ""
    parts.append(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="3"{dash} marker-end="url(#head)"/>')


parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
parts.append(
    '<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" '
    f'orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/></marker></defs>'
)
parts.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

text(40, 54, "Receipt Extraction with LLMs: Technical Architecture", 36, weight="bold", anchor="start")
text(40, 92, "Receipt photo (+ optional question) → structured JSON: company, date, address, total", LABEL_SIZE, color=SUB, anchor="start")

rect(30, 116, 1410, 944, ZONE_FILL, NEUTRAL_STROKE, dash="12 9", rx=20)
text(56, 154, "User's computer (local)", 26, weight="bold", color=SUB, anchor="start")
rect(1470, 116, 420, 944, ORANGE_FILL, ORANGE, dash="12 9", rx=20)
text(1680, 154, "External service", 26, weight="bold", color=ORANGE)
text(1680, 186, "(Google Cloud)", 26, weight="bold", color=ORANGE)

box(60, 175, 280, 150, "User", ["photo + question"])
box(580, 175, 300, 150, "Gradio UI", ["ui/app.py"])
box(1100, 175, 310, 150, "FastAPI backend", ["app/main.py", "/extract/compare: A + B"])

box(60, 440, 640, 150, "Pipeline A: OpenCV + EasyOCR", ["EasyOCR: open-source · CPU · en, tr"],
    fill=BLUE_FILL, stroke=BLUE)
box(840, 440, 380, 150, "Pipeline B: VLM", ["app/vlm_pipeline/"], fill=BLUE_FILL, stroke=BLUE)

box(330, 730, 560, 150, "Shared extraction", ["prompts · validation · retry"])
box(1010, 730, 380, 150, "LLM client", ["used by pipeline A"])

box(1495, 450, 370, 276, "Google Gemini API", ["gemini-3.5-flash-lite", "commercial API",
    "precision not disclosed", "by the provider"], fill="#FFFFFF", stroke=ORANGE)

rect(60, 960, 1350, 70, "#FFFFFF", NEUTRAL_STROKE, dash="10 8", rx=12, sw=2)
text(735, 1004, "Offline evaluation (evaluation/) - not part of a user request", LABEL_SIZE, color=SUB)

arrow([(340, 222), (576, 222)])
label(458, 206, "photo + question")
arrow([(576, 278), (344, 278)], dashed=True)
label(458, 312, "Receipt JSON")
arrow([(880, 222), (1096, 222)])
label(988, 206, "image + question")
arrow([(1096, 278), (884, 278)], dashed=True)
label(988, 312, "Receipt JSON")

arrow([(1130, 325), (1130, 385), (360, 385), (360, 436)])
label(745, 393, "/extract/ocr")
arrow([(1190, 325), (1190, 436)])
label(1202, 400, "/extract/vlm", anchor="start")

arrow([(450, 590), (450, 726)])
label(462, 668, "OCR text", anchor="start")
arrow([(870, 590), (870, 726)])
label(858, 668, "prompt, validation", anchor="end")

arrow([(890, 805), (1006, 805)])
label(948, 790, "prompt")

arrow([(1220, 500), (1491, 500)])
label(1232, 485, "image + prompt", anchor="start")

arrow([(1390, 805), (1680, 805), (1680, 730)])
label(1484, 790, "text + prompt", anchor="start")

parts.append("</svg>")
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("architecture.svg")
out.write_text("\n".join(parts), encoding="utf-8")

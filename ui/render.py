"""HTML for the results view. Pure functions: no Gradio, no network, easy to test. Owner: (7)"""
from __future__ import annotations

import html
from typing import Any, Optional

from evaluation.metrics import FIELDS, field_match, is_missing

FIELD_LABELS = {"company": "Company", "date": "Date", "address": "Address", "total": "Total"}

METHODS = {
    "ocr_llm": ("OCR + LLM", "OCR reads the text, then an LLM extracts the fields"),
    "vlm": ("VLM", "A vision-language model reads the image directly"),
}

EMPTY = "—"

# Where each part runs (R3). The OCR step does not report itself in the API response,
# so it is written here; ui/tests checks it against app/ocr_pipeline/pipeline.py.
LOCAL_STEPS = {"ocr_llm": [("EasyOCR (en, tr)", "this computer, CPU")]}
PROVIDERS = {  # model prefix returned by the backend -> where that model runs
    "gemini": "Google Gemini API, cloud",
    "ollama": "Ollama, this computer",
}


# ---------------------------------------------------------------- API -> dict

def unpack(block: Any) -> dict:
    """Turn one pipeline block from the API into a flat dict the UI can render.

    Works with the detailed pipeline dict ({"receipt", "latency_s", "ocr_text", "attempts",
    "error", ...}), the same dict nested under "result", the older {"result": Receipt,
    "latency_s"} shape, and an {"error": "..."} block.
    """
    if not isinstance(block, dict):
        return _result(error="No response for this method.")

    inner = block.get("result") if isinstance(block.get("result"), dict) else {}
    if "receipt" in inner:          # detailed response nested under "result"
        detail, receipt = inner, inner.get("receipt")
    elif "receipt" in block:        # detailed response at the top level
        detail, receipt = block, block.get("receipt")
    else:
        detail, receipt = inner, inner
    receipt = receipt if isinstance(receipt, dict) else {}

    def pick(key):
        for source in (detail, block):
            if key in source and source[key] is not None:
                return source[key]
        return None

    partial = bool(pick("partial"))
    error = pick("error")
    has_values = any(not is_missing(v) for v in receipt.values())
    if error and has_values:  # some fields were recovered: a warning, not a failure
        partial, error = True, None

    return _result(
        fields={f: receipt.get(f) for f in FIELDS},
        answer=receipt.get("answer"),
        evidence=receipt.get("evidence"),
        latency_s=pick("latency_s"),
        ocr_text=pick("ocr_text"),
        attempts=pick("attempts"),
        partial=partial,
        error=error,
        model=pick("model"),
        input_tokens=pick("input_tokens"),
        output_tokens=pick("output_tokens"),
    )


def _result(fields=None, answer=None, evidence=None, latency_s=None, ocr_text=None,
            attempts=None, partial=False, error=None, model=None,
            input_tokens=None, output_tokens=None) -> dict:
    return {
        "fields": fields or {f: None for f in FIELDS},
        "answer": answer, "evidence": evidence, "latency_s": latency_s,
        "ocr_text": ocr_text, "attempts": attempts, "partial": partial, "error": error,
        "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens,
    }


def usage_line(result: dict) -> str:
    """Token use, e.g. '1,529 in / 578 out tokens'."""
    tin, tout = result.get("input_tokens"), result.get("output_tokens")
    if isinstance(tin, int) and isinstance(tout, int) and (tin or tout):
        return f"{tin:,} in / {tout:,} out tokens"
    return ""


def run_steps(key: str, result: dict) -> list[tuple[str, str]]:
    """[(component, where it runs)] for one method, e.g. [('EasyOCR (en, tr)', 'this computer, CPU'),
    ('gemini-3.5-flash-lite', 'Google Gemini API, cloud')]."""
    steps = list(LOCAL_STEPS.get(key, []))
    model = result.get("model")
    if model and model != "custom":
        provider, _, name = str(model).partition("/")
        steps.append((name or provider, PROVIDERS.get(provider, provider)))
    return steps


def status(result: dict) -> tuple[str, str]:
    """(css class, label) for the badge on a method card."""
    if result["error"]:
        return "error", "Failed"
    if all(is_missing(v) for v in result["fields"].values()) and is_missing(result["answer"]):
        return "empty", "No fields returned"
    if result["partial"]:
        return "partial", "Partial result"
    attempts = result["attempts"]
    return "ok", f"OK after {attempts} attempts" if attempts and attempts > 1 else "OK"


# ---------------------------------------------------------------- HTML pieces

def _e(value: Any) -> str:
    return html.escape(str(value))


def fmt(field: str, value: Any) -> str:
    if is_missing(value):
        return EMPTY
    if field == "total":
        try:
            return f"{float(value):.2f}"
        except (TypeError, ValueError):
            pass
    return str(value)


def header(online: Optional[bool]) -> str:
    if online is None:
        pill = '<span class="rx-pill">Checking the backend…</span>'
    elif online:
        pill = '<span class="rx-pill on"><i></i>Backend connected</span>'
    else:
        pill = ('<span class="rx-pill off"><i></i>Backend not running. '
                'Start it with <code>python run.py</code></span>')
    return (
        '<header class="rx-header">'
        '<div class="rx-brand"><div class="rx-logo" aria-hidden="true"></div><div>'
        "<h1>Receipt Extraction with LLMs</h1>"
        "<p>Upload a receipt photo and compare what two methods read from it: "
        "OCR followed by an LLM, and a vision-language model that looks at the image directly.</p>"
        f"</div></div>{pill}</header>"
    )


def placeholder() -> str:
    """Empty state: a blank receipt waiting to be filled in."""
    lines = "".join('<span class="rx-blank-line"></span>' for _ in range(5))
    return (
        '<div class="rx-paper rx-blank">'
        '<div class="rx-paper-title">Extracted fields</div>'
        f'<div class="rx-blank-lines">{lines}</div>'
        "<p><b>Pick a receipt to start.</b><br>"
        "Upload a photo or choose one of the examples below, then select <b>Analyse receipt</b>.</p>"
        "</div>"
    )


def error_banner(message: str) -> str:
    return (
        '<div class="rx-banner" role="alert"><b>The receipt could not be analysed.</b>'
        f"<span>{_e(message)}</span></div>"
    )


def _method_name(key: str) -> str:
    return METHODS.get(key, (key, ""))[0]


def cards(results: dict[str, dict], question: Optional[str]) -> str:
    """One card per method: status, latency (with a bar for comparison), answer to the question."""
    latencies = {
        k: r["latency_s"] for k, r in results.items()
        if isinstance(r["latency_s"], (int, float)) and r["latency_s"] > 0 and not r["error"]
    }
    slowest = max(latencies.values(), default=0)
    fastest = min(latencies, key=latencies.get) if len(latencies) == 2 else None

    out = []
    for key, result in results.items():
        name, subtitle = METHODS.get(key, (key, ""))
        css, label = status(result)
        latency = result["latency_s"]

        timing = ""
        if isinstance(latency, (int, float)):
            width = 100 * latency / slowest if slowest else 0
            timing = (
                '<div class="rx-timing">'
                f'<span class="rx-seconds">{latency:.2f} s</span>'
                + ('<span class="rx-faster">Faster</span>' if key == fastest else "")
                + f'<span class="rx-bar"><span style="width:{width:.0f}%"></span></span></div>'
            )

        steps = run_steps(key, result)
        steps_html = (
            '<dl class="rx-steps">'
            + "".join(f"<div><dt>{_e(c)}</dt><dd>{_e(w)}</dd></div>" for c, w in steps)
            + "</dl>"
        ) if steps else ""
        usage = usage_line(result)
        usage_html = steps_html + (f'<p class="rx-usage">{_e(usage)}</p>' if usage else "")

        if result["error"]:
            body = f'<p class="rx-error-msg">{_e(result["error"])}</p>'
        elif question:
            answer = result["answer"]
            if is_missing(answer):
                answer_html = '<div class="rx-a rx-none">No answer returned</div>'
            else:
                # short values ("1600.17") look like a printed total; sentences stay readable
                long = " long" if len(str(answer)) > 24 else ""
                answer_html = f'<div class="rx-a{long}">{_e(answer)}</div>'
            evidence = result["evidence"]
            body = (
                f'<div class="rx-answer"><div class="rx-q">{_e(question)}</div>{answer_html}'
                + (f'<div class="rx-evidence">From the receipt: “{_e(evidence)}”</div>'
                   if not is_missing(evidence) else "")
                + "</div>"
            )
        elif css == "empty":
            body = '<p class="rx-muted">This method returned no values for this receipt.</p>'
        else:
            body = ""

        out.append(
            f'<article class="rx-card m-{_e(key)}">'
            f'<div class="rx-card-head"><div><h3>{_e(name)}</h3><p>{_e(subtitle)}</p></div>'
            f'<span class="rx-status {css}">{_e(label)}</span></div>'
            f"{timing}{usage_html}{body}</article>"
        )
    return f'<div class="rx-cards cols-{len(out)}">{"".join(out)}</div>'


def _leader(label: str, value: str) -> str:
    """A receipt-style summary line: label ........ value"""
    return f'<div class="rx-line"><span>{label}</span><i></i><b>{value}</b></div>'


def table(results: dict[str, dict], gold: Optional[dict]) -> str:
    """The extracted fields printed like a receipt: methods side by side, expected values when known."""
    keys = [k for k in results if not results[k]["error"]]
    if not keys:
        return ""
    both = len(keys) == 2

    head = "".join(f'<th><span class="rx-dot m-{_e(k)}"></span>{_e(_method_name(k))}</th>' for k in keys)
    if gold:
        head += "<th>Expected</th>"
    if both:
        head += '<th class="rx-center">Agree</th>'

    rows, agree, filled, correct = [], 0, 0, {k: 0 for k in keys}
    for field in FIELDS:
        cells = []
        for k in keys:
            value = results[k]["fields"].get(field)
            css, mark = ("none" if is_missing(value) else ""), ""
            if gold:
                ok = field_match(field, gold, results[k]["fields"])
                correct[k] += ok
                css += " ok" if ok else " bad"
                mark = (
                    '<span class="rx-mark" title="Matches the expected value">✓</span>' if ok
                    else '<span class="rx-mark" title="Does not match the expected value">✗</span>'
                )
            cells.append(f'<td class="{css.strip()}"><span class="rx-val">{_e(fmt(field, value))}</span>{mark}</td>')
        if gold:
            cells.append(f'<td class="rx-gold">{_e(fmt(field, gold.get(field)))}</td>')
        if both:
            a, b = (results[k]["fields"] for k in keys)
            if is_missing(a.get(field)) and is_missing(b.get(field)):
                mark = EMPTY  # nothing to compare: not counted as agreement
            else:
                filled += 1
                same = field_match(field, a, b)
                agree += same
                mark = "✓" if same else "≠"
            cells.append(f'<td class="rx-center">{mark}</td>')
        rows.append(f"<tr><th scope=\"row\">{FIELD_LABELS[field]}</th>{''.join(cells)}</tr>")

    summary = []
    if gold:
        for k in keys:
            summary.append(_leader(f"{_e(_method_name(k))} correct", f"{correct[k]}/{len(FIELDS)}"))
    if both and filled:
        summary.append(_leader("Methods agree", f"{agree}/{filled}"))

    caption = ""
    if gold:
        kind = {"trap": "a trap case", "hard": "a hard case"}.get(gold.get("difficulty"), "a labelled receipt")
        note = f" Note: {_e(gold['notes'])}." if gold.get("notes") else ""
        caption = (
            f'<p class="rx-caption">{_e(gold.get("id", "This receipt"))} is {kind} from '
            f'<code>{_e(gold.get("_source", "data/"))}</code>.{note}</p>'
        )

    return (
        '<section class="rx-paper" lang="en">'
        '<div class="rx-paper-title">Extracted fields</div>'
        f'<table class="rx-table"><thead><tr><th>Field</th>{head}</tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table>"
        + (f'<div class="rx-summary">{"".join(summary)}</div>' if summary else "")
        + "</section>"
        + caption
    )


def ocr_text(results: dict[str, dict]) -> str:
    text = results.get("ocr_llm", {}).get("ocr_text")
    if text:
        return text
    if "ocr_llm" not in results:
        return "OCR + LLM was not run for this request."
    return "The backend does not return the OCR text yet."

"""Evaluate one or more methods against the ground truth and write the results table.

Run from the repository root:

    python -m evaluation.evaluate --set sroie-subset100 \
        --pred "OCR+LLM=evaluation/predictions/ocr_llm_sroie-subset100.jsonl" \
        --pred "VLM=evaluation/predictions/vlm_sroie-subset100.jsonl"

Sets: sroie-subset100 (main result), sroie-test, turkish-test (extra observation),
turkish-dev (only for tuning, never for the final table).

Prediction file: one JSON object per line with `id` and any of company, address,
date, total, plus optional `latency_s` and `error`. A receipt with no prediction,
or with `error`, counts as all fields wrong. Owner: (6) Evaluation Engineer.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from itertools import combinations
from pathlib import Path

from evaluation.metrics import FIELDS, compare_receipt, is_missing, latency_stats, score

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

SETS = {
    "sroie-subset100": (DATA / "sroie" / "labels.jsonl", lambda r: r.get("subset100") is True),
    "sroie-test": (DATA / "sroie" / "labels.jsonl", lambda r: True),
    "turkish-test": (DATA / "turkish" / "labels.jsonl", lambda r: r.get("split") == "test"),
    "turkish-dev": (DATA / "turkish" / "labels.jsonl", lambda r: r.get("split") == "dev"),
}


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_gold(set_name: str) -> list[dict]:
    path, keep = SETS[set_name]
    rows = [r for r in read_jsonl(path) if keep(r)]
    if set_name == "sroie-subset100" and len(rows) != 100:
        sys.exit(f"sroie-subset100 should have 100 receipts, found {len(rows)}")
    return rows


def load_predictions(path: Path) -> dict[str, dict]:
    return {r["id"]: r for r in read_jsonl(path)}


def align(golds: list[dict], preds_by_id: dict[str, dict], name: str) -> list[dict]:
    missing = [g["id"] for g in golds if g["id"] not in preds_by_id]
    extra = set(preds_by_id) - {g["id"] for g in golds}
    if missing:
        print(f"[{name}] WARNING: {len(missing)} receipts have no prediction "
              f"(counted as wrong): {missing[:5]}{'...' if len(missing) > 5 else ''}", file=sys.stderr)
    if extra:
        print(f"[{name}] note: {len(extra)} predictions are not in this set and are ignored",
              file=sys.stderr)
    aligned = []
    for g in golds:
        p = dict(preds_by_id.get(g["id"], {"error": "no prediction"}))
        if p.get("error"):  # a failed run must not get credit for partial output
            p = {"id": g["id"], "error": p["error"], "latency_s": p.get("latency_s")}
        aligned.append(p)
    return aligned


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def count(c: dict) -> str:
    return f"{c['correct']}/{c['n']}"


def results_table(scores: dict[str, dict], latencies: dict[str, dict | None]) -> str:
    names = list(scores)
    header = ["Metric", *names]
    rows = []
    for f in FIELDS:
        rows.append([f"{f} accuracy",
                     *[f"{pct(scores[m]['fields'][f]['accuracy'])} ({count(scores[m]['fields'][f])})"
                       for m in names]])
    rows.append(["mean field accuracy", *[pct(scores[m]["mean_field_accuracy"]) for m in names]])
    rows.append(["all 4 fields correct",
                 *[f"{pct(scores[m]['all_correct']['accuracy'])} ({count(scores[m]['all_correct'])})"
                   for m in names]])
    for f in FIELDS:
        rows.append([f"{f} F1", *[f"{scores[m]['fields'][f]['f1']:.3f}" for m in names]])
    rows.append(["micro F1 (all fields)", *[f"{scores[m]['micro']['f1']:.3f}" for m in names]])
    if any(latencies.values()):
        rows.append(["latency mean / median (s)",
                     *[f"{latencies[m]['mean']:.2f} / {latencies[m]['median']:.2f}" if latencies[m] else "-"
                       for m in names]])
    return md_table(header, rows)


def ci_table(scores: dict[str, dict]) -> str:
    names = list(scores)
    rows = []
    for f in FIELDS:
        rows.append([f, *[f"{pct(scores[m]['fields'][f]['ci_low'])} – {pct(scores[m]['fields'][f]['ci_high'])}"
                          for m in names]])
    return md_table(["Field (accuracy, 95% Wilson CI)", *names], rows)


def md_table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def paired_table(golds, matches: dict[str, list[dict]], a: str, b: str) -> str:
    rows = []
    for f in FIELDS:
        both = only_a = only_b = neither = 0
        for ma, mb in zip(matches[a], matches[b]):
            both += ma[f] and mb[f]
            only_a += ma[f] and not mb[f]
            only_b += mb[f] and not ma[f]
            neither += not ma[f] and not mb[f]
        rows.append([f, str(both), str(only_a), str(only_b), str(neither)])
    return md_table(["Field", "Both correct", f"Only {a}", f"Only {b}", "Both wrong"], rows)


def difficulty_table(golds, matches: dict[str, list[dict]]) -> str | None:
    levels = sorted({g.get("difficulty") for g in golds if g.get("difficulty")})
    if not levels:
        return None
    names = list(matches)
    rows = []
    for level in levels:
        idx = [i for i, g in enumerate(golds) if g.get("difficulty") == level]
        cells = []
        for m in names:
            ok = sum(all(matches[m][i].values()) for i in idx)
            cells.append(f"{ok}/{len(idx)}")
        rows.append([level, *cells])
    return md_table(["Difficulty (all 4 fields correct)", *names], rows)


def error_report(golds, preds_by_method: dict[str, list[dict]], matches) -> str:
    out = ["# Errors (wrong fields per receipt)\n",
           "Use one of these as the failure example in the report (Limitations).\n"]
    for m, preds in preds_by_method.items():
        wrong = []
        for g, p, mt in zip(golds, preds, matches[m]):
            bad = [f for f in FIELDS if not mt[f]]
            if bad:
                wrong.append((len(bad), g, p, bad))
        wrong.sort(key=lambda t: (-t[0], t[1]["id"]))
        out.append(f"\n## {m}: {len(wrong)} of {len(golds)} receipts have at least one wrong field\n")
        for _, g, p, bad in wrong:
            out.append(f"### {g['id']}  ({', '.join(bad)})")
            if g.get("difficulty") or g.get("notes"):
                out.append(f"_{g.get('difficulty', '')} {g.get('notes', '')}_".strip())
            if p.get("error"):
                out.append(f"- run error: `{p['error']}`")
            for f in bad:
                shown = p.get(f)
                out.append(f"- **{f}** — expected: `{g.get(f)}` — got: `{'null' if is_missing(shown) else shown}`")
            out.append("")
    return "\n".join(out)


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([header, *rows])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", required=True, choices=SETS)
    ap.add_argument("--pred", action="append", required=True, metavar="NAME=FILE",
                    help="method name and its predictions file (repeat for each method)")
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: evaluation/results/<set>)")
    args = ap.parse_args(argv)

    golds = load_gold(args.set)
    out_dir = args.out or ROOT / "evaluation" / "results" / args.set
    out_dir.mkdir(parents=True, exist_ok=True)

    preds_by_method: dict[str, list[dict]] = {}
    for spec in args.pred:
        name, _, file = spec.partition("=")
        if not file:
            ap.error(f"--pred must look like NAME=FILE, got {spec!r}")
        preds_by_method[name] = align(golds, load_predictions(Path(file)), name)

    matches = {m: [compare_receipt(g, p) for g, p in zip(golds, preds)]
               for m, preds in preds_by_method.items()}
    scores = {m: score(golds, preds) for m, preds in preds_by_method.items()}
    latencies = {m: latency_stats(p.get("latency_s") for p in preds)
                 for m, preds in preds_by_method.items()}

    models = {m: sorted({p["model"] for p in preds if p.get("model")}) for m, preds in preds_by_method.items()}
    for m, used in models.items():
        if len(used) > 1:
            print(f"[{m}] WARNING: predictions come from several models {used}; "
                  "re-run so that one model produced the whole file", file=sys.stderr)
    if len({tuple(v) for v in models.values()}) > 1:
        print(f"WARNING: methods used different models: {models}", file=sys.stderr)
    model_line = "Models: " + "; ".join(f"{m} = {', '.join(v) or 'not recorded'}" for m, v in models.items())

    parts = [f"# Results: {args.set} (n = {len(golds)})\n", model_line + "\n",
             results_table(scores, latencies), "\n\n## Confidence intervals\n", ci_table(scores)]
    for a, b in combinations(preds_by_method, 2):
        parts += [f"\n\n## Paired comparison: {a} vs {b}\n", paired_table(golds, matches, a, b)]
    diff = difficulty_table(golds, matches)
    if diff:
        parts += ["\n\n## By difficulty\n", diff]
    report = "\n".join(parts) + "\n"
    (out_dir / "results_table.md").write_text(report, encoding="utf-8")
    (out_dir / "errors.md").write_text(error_report(golds, preds_by_method, matches), encoding="utf-8")

    write_csv(out_dir / "results_table.csv",
              ["method", "field", "correct", "n", "accuracy", "ci_low", "ci_high",
               "precision", "recall", "f1"],
              [[m, f, v["correct"], v["n"], round(v["accuracy"], 4), round(v["ci_low"], 4),
                round(v["ci_high"], 4), round(v["precision"], 4), round(v["recall"], 4), round(v["f1"], 4)]
               for m, s in scores.items() for f, v in s["fields"].items()]
              + [[m, "ALL_FIELDS_CORRECT", s["all_correct"]["correct"], s["all_correct"]["n"],
                  round(s["all_correct"]["accuracy"], 4), round(s["all_correct"]["ci_low"], 4),
                  round(s["all_correct"]["ci_high"], 4), "", "", ""] for m, s in scores.items()]
              + [[m, "MICRO", "", "", "", "", "", round(s["micro"]["precision"], 4),
                  round(s["micro"]["recall"], 4), round(s["micro"]["f1"], 4)] for m, s in scores.items()])
    write_csv(out_dir / "per_receipt.csv",
              ["id", "method", *FIELDS, "latency_s", "error"],
              [[g["id"], m, *[int(matches[m][i][f]) for f in FIELDS],
                preds_by_method[m][i].get("latency_s", ""), preds_by_method[m][i].get("error", "")]
               for m in preds_by_method for i, g in enumerate(golds)])

    print(report)
    print(f"Files written to {out_dir}", file=sys.stderr)


if __name__ == "__main__":
    main()

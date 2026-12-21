"""The blind window (docs/robustness-plan.md section 1): real news from 1 Jul to 30 Nov 2025 that
the system has never seen, run once with the frozen prompts.

    uv run python eval/run_blind.py --cache record    # needs ANTHROPIC_API_KEY; refuses once blind.md exists
    uv run python eval/run_blind.py --cache replay    # zero API calls, always allowed
    uv run python eval/run_blind.py --embedder fastembed --cache record   # MiniLM notes, on a laptop

Items: data/corpus/blind.jsonl (D6 typhoons at Shanghai and Ningbo, D7 Rotterdam strike, BX
near-misses and look-alikes), checked labels, pre-registered in one commit before any model call.
Two columns, as in the final test run: full (prompt v2.1, exposure, retrieval, Sonnet notes, case
store) into data/runs/blind/, and minimal (one-line prompt, triage and linking only) into
data/runs/blind_minimal/. Cache data/cache/blind.jsonl. Windows from data/ground_truth/blind.csv.
With --embedder fastembed only the full column runs, into data/runs/blind_minilm/, with note calls
keyed under the cache variant "minilm"; it writes eval/results/blind_minilm.md and .json.
Writes eval/results/blind.json and eval/results/blind.md.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.check_citations import check_alerts, clause_texts  # noqa: E402
from eval.metrics import Row, evaluate, load_windows  # noqa: E402
from eval.run_dev import stop_on_api_errors, budget_trips, cases_per_disruption, rows_from_run  # noqa: E402
from sdm.cache import CACHE_DIR, CacheMode, ModelCache  # noqa: E402
from sdm.corpus import BLIND_DISRUPTIONS, BLIND_PATH, CORPUS_DIR, Item, load_corpus  # noqa: E402
from sdm.costs import PRICES_USD_PER_MTOK  # noqa: E402
from sdm.mitigation import NoteMaker  # noqa: E402
from sdm.paths import DATA_DIR, ROOT  # noqa: E402
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline  # noqa: E402
from sdm.replay import ReplayRecord  # noqa: E402
from sdm.triage import FEW_SHOT_URLS  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
LOOKALIKES_PATH = CORPUS_DIR / "blind_lookalikes.json"
BLIND_CSV = DATA_DIR / "ground_truth" / "blind.csv"
CACHE_PATH = CACHE_DIR / "blind.jsonl"
PREREG_SUBJECT = "Pre-register the blind window"
THREADS = {"D6": "Typhoons close Shanghai and Ningbo", "D7": "Rotterdam lashers' strike"}
# Per embedder: the run folders, the note cache variant and the result files.
EMBEDDERS = {
    "hash": {"out": {"minimal": RUNS_DIR / "blind_minimal", "full": RUNS_DIR / "blind"}, "variant": "",
             "results": "blind"},
    "fastembed": {"out": {"full": RUNS_DIR / "blind_minilm"}, "variant": "minilm", "results": "blind_minilm"},
}
EXPECTATION = (
    "Expected before the run (docs/robustness-plan.md section 1, from the labelling guide): D6 and D7 items are "
    "relevant, `logistics`, severity 2 by rule 5 (delays inside the 12 extra days every part's cover absorbs; 3 "
    "only where a report says delays beyond about four weeks), lanes L1 for D6 and L1 and L2 for D7, with S21 or "
    "S22 when the carrier is named. So the right result is: every port item flagged relevant and linked to its "
    "lanes, no alert on D6 or D7 unless an item is labelled 3 or more, and no alert on any BX item.")


class SpendLimit(RuntimeError):
    pass


def load_blind(path: Path = BLIND_PATH) -> list[Item]:
    """The blind items. Every item must carry checked labels: the run scores against them."""
    items = load_corpus(path)
    unchecked = [i.id for i in items if i.labels is None or i.label_status == "draft"]
    if unchecked:
        raise ValueError(f"{len(unchecked)} blind items have no checked labels (e.g. {unchecked[0]}). "
                         "Label them before the run (eval/agreement.md).")
    return items


def gold_alert(item: Item) -> bool:
    """The alert rule of eval/README.md on the gold labels."""
    g = item.labels
    return bool(g and g.is_relevant and (g.severity or 0) >= 3 and g.entity_ids)


def expected_alerts(items: list[Item]) -> dict[str, list[str]]:
    """Per thread (D6, D7, distractor), the items whose gold labels make an alert."""
    out: dict[str, list[str]] = {d: [] for d in (*BLIND_DISRUPTIONS, "distractor")}
    for i in sorted(items, key=lambda i: (i.date, i.id)):
        if gold_alert(i):
            out.setdefault(i.disruption_id, []).append(i.id)
    return out


def spend_guard(max_usd: float, label: str):
    """on_record callback for replay: stops the run once its model calls pass max_usd."""
    spent = 0.0

    def guard(record: ReplayRecord) -> None:
        nonlocal spent
        for call in record.model_calls:
            price_in, price_out = PRICES_USD_PER_MTOK[call.model]
            spent += (call.usage.input_tokens * price_in + call.usage.output_tokens * price_out) / 1e6
        if spent > max_usd:
            raise SpendLimit(f"Spend for {label} passed USD {max_usd:.2f} at {record.item_id}.")

    return guard


def _fmt_ids(ids) -> str:
    return ", ".join(sorted(ids)) or "none"


def describe(relevant: bool, event_type, severity, ids) -> str:
    if not relevant:
        return "not relevant"
    kind = getattr(event_type, "value", event_type) or "no type"
    return f"{kind} sev {severity if severity is not None else '?'}, {_fmt_ids(ids)}"


def misses(rows: list[Row], items: dict[str, Item]) -> list[dict]:
    """Every item where the prediction differs from the gold labels on relevance, the alert
    decision, the event type, severity by more than one, or the linked IDs."""
    out = []
    for r in sorted(rows, key=lambda r: (r.date, r.item_id)):
        g, t = r.gold, r.triage
        why = []
        if r.pred_relevant != g.is_relevant:
            why.append("relevance")
        if r.alert != gold_alert(items[r.item_id]):
            why.append("alert")
        if g.is_relevant and r.pred_relevant:
            if t.event_type != g.event_type:
                why.append("event type")
            if t.severity is None or g.severity is None or abs(t.severity - g.severity) > 1:
                why.append("severity")
            if r.pred_ids("all") != r.gold_ids("all"):
                why.append("linking")
        if why:
            out.append({"item_id": r.item_id, "date": r.date.isoformat(), "why": why,
                        "gold": describe(g.is_relevant, g.event_type, g.severity, r.gold_ids("all")),
                        "predicted": describe(t.is_relevant, t.event_type, t.severity, r.pred_ids("all")),
                        "headline": items[r.item_id].headline})
    return out


def flagged(out_dir: Path) -> list[str]:
    """Items whose triage could not be done or whose stock check raised a flag."""
    ids = []
    for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
        res = json.loads(line)["result"]
        if res["triage"].get("error") or (res.get("assessment") or {}).get("flags"):
            ids.append(res["item_id"])
    return ids


def prereg_commit() -> str:
    """Short hash of the pre-registration commit, or 'not found' outside a git checkout."""
    try:
        out = subprocess.run(["git", "log", "--format=%h", f"--grep={PREREG_SUBJECT}", "-n", "1"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "not found"
    return out or "not found"


def _f(x, d=2, pct=False) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.{d}f}"


def thread_line(d: str, m: dict, expected: list[str]) -> str:
    a = m["alerting"]["disruptions"].get(d)
    if a is None:
        return f"{d}: no items."
    head = f"{d} ({THREADS[d]}): {a['items']} items, {a['alerts']} alerts against {len(expected)} expected"
    if expected:
        tta = a.get("time_to_alert_days")
        return (f"{head}; time to alert {tta if tta is not None else 'none, no alert on the right entity'} days "
                f"(first alert {a['first_alert'] or 'none'}).")
    return f"{head}; no alert expected" + (f", first alert {a['first_alert']} on {a['first_alert_date']}."
                                           if a["first_alert"] else ", none raised.")


def write_report(summary: dict, items: list[Item], lookalikes: dict[str, str], prereg: str,
                 title: str = "Blind window, autumn 2025") -> list[str]:
    cols = list(summary)
    m = {c: summary[c]["metrics"] for c in cols}
    exp = expected_alerts(items)
    n = {k: sum(i.disruption_id == k for i in items) for k in (*BLIND_DISRUPTIONS, "distractor")}
    lines = [f"# {title}", "",
             f"{len(items)} real news items from 1 Jul to 30 Nov 2025 that the system had never seen: D6 {n['D6']}, "
             f"D7 {n['D7']}, BX near-misses and look-alikes {n['distractor']}. Labels `checked` (eval/agreement.md, "
             f"\"Blind window\"), pre-registered in commit `{prereg}` before any model call on a blind item. Prompts "
             "frozen at v2.1; nothing was tuned on these items or after this run. Definitions: `eval/README.md`.", "",
             "## What was expected", "", EXPECTATION,
             f" By the gold labels: {len(exp['D6'])} alert-worthy items on D6, {len(exp['D7'])} on D7, "
             f"{len(exp['distractor'])} among BX.", "",
             "## What happened", "",
             "| Metric | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]

    def row(label, fn):
        cells = []
        for c in cols:
            try:
                cells.append(fn(m[c], c))
            except (KeyError, TypeError):
                cells.append("n/a")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")

    row("Relevance precision", lambda x, c: _f(x["relevance"]["precision"]))
    row("Relevance recall", lambda x, c: _f(x["relevance"]["recall"]))
    row("Relevance F1", lambda x, c: _f(x["relevance"]["f1"]))
    row("Event type accuracy (relevant items)", lambda x, c: _f(x["event_type"]["accuracy"], pct=True))
    row("Severity exact", lambda x, c: _f(x["severity"]["exact"], pct=True))
    row("Severity within one", lambda x, c: _f(x["severity"]["within_one"], pct=True))
    row("Linking F1, all IDs", lambda x, c: _f(x["linking"]["all"]["f1"]))
    for d in BLIND_DISRUPTIONS:
        row(f"Alerts on {d} items (expected {len(exp[d])})",
            lambda x, c, d=d: str(x["alerting"]["disruptions"].get(d, {}).get("alerts", "n/a")))
    row(f"False alarms on BX items (expected {len(exp['distractor'])})",
        lambda x, c: str(x["alerting"]["false_alarms"]["count"]))
    row("False alarms per 100 BX items", lambda x, c: _f(x["alerting"]["false_alarms"]["per_100_distractors"], d=1))
    row("USD per item, all models", lambda x, c: _f(x["cost"]["usd_per_item"], d=5))
    row("Budget trips", lambda x, c: str(summary[c]["budget_trips"]))
    row("Flagged items", lambda x, c: str(len(summary[c]["flagged"])))
    lines.append("")
    for c in cols:
        lines += [f"Threads, {c}:", ""] + [f"- {thread_line(d, m[c], exp[d])}" for d in BLIND_DISRUPTIONS] + [""]
        fa = m[c]["alerting"]["false_alarms"]["items"]
        lines.append(f"False alarms, {c}: " + (", ".join(f"{i} (mimics {lookalikes.get(i, '?')})" for i in fa)
                                               or "none") + ".")
        if summary[c]["flagged"]:
            lines.append(f"Flagged items, {c}: {', '.join(summary[c]['flagged'])}.")
        cit = summary[c].get("citations")
        if cit and cit.get("notes"):
            lines.append(f"Notes, {c}: {cit['notes']} drafted, citations resolving {cit['citations_resolved']} of "
                         f"{cit['citations']}, quotes matching {cit['quotes_ok']} of {cit['options']}.")
        cases = summary[c].get("cases")
        if cases:
            lines.append(f"Cases opened, {c}: " + ", ".join(f"{d} {k}" for d, k in cases.items()) + ".")
        lines.append("")
    for c in cols:
        rows = summary[c]["misses"]
        lines += [f"## Every miss, {c} ({len(rows)} items)", ""]
        if not rows:
            lines += ["None.", ""]
            continue
        lines += ["| Item | Date | Where | Gold | Predicted | Headline |", "|---|---|---|---|---|---|"]
        lines += [f"| {r['item_id']} | {r['date']} | {', '.join(r['why'])} | {r['gold']} | {r['predicted']} | "
                  f"{r['headline'].replace('|', '/')} |" for r in rows]
        lines.append("")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="hash")
    parser.add_argument("--max-usd", type=float, default=3.0, help="spend guard for the whole run")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    setup = EMBEDDERS[args.embedder]
    report = RESULTS / f"{setup['results']}.md"
    if report.exists() and CacheMode(args.cache) is not CacheMode.REPLAY:
        print(f"{report.name} exists: the blind run has happened. Only --cache replay is allowed now.")
        return 1
    items = load_blind(BLIND_PATH)
    scored = {i.id: i for i in items if i.url not in FEW_SHOT_URLS}
    lookalikes = json.loads(LOOKALIKES_PATH.read_text(encoding="utf-8"))
    cache = ModelCache(CACHE_PATH, args.cache)
    windows = load_windows(BLIND_CSV)
    maker = NoteMaker.from_docs(embedder=args.embedder, note_variant=setup["variant"])
    configs = {"minimal": PipelineConfig(prompt="minimal", assess_exposure=False),
               "full": PipelineConfig(prompt="full", retrieve=maker.retrieve, write_note=maker.write_note)}
    clauses = clause_texts()
    guard = spend_guard(args.max_usd, f"the blind run ({args.embedder})")
    summary = {}
    for name, out in setup["out"].items():
        alerts, _ = run_pipeline(items, cache, configs[name], out, on_record=guard)
        if stop_on_api_errors(out, f"the blind run ({name})"):
            return 1
        rows = rows_from_run(out, scored)
        summary[name] = {"metrics": evaluate(rows, windows), "alerts": len(alerts), "budget_trips": budget_trips(out),
                         "cases": cases_per_disruption(out, scored), "flagged": flagged(out),
                         "citations": check_alerts(alerts, clauses), "misses": misses(rows, scored)}
        print(f"{name}: {len(alerts)} alerts, {len(summary[name]['misses'])} misses")
    title = "Blind window, autumn 2025" + (" (MiniLM notes)" if args.embedder == "fastembed" else "")
    lines = write_report(summary, items, lookalikes, prereg_commit(), title)
    out_json = {c: {k: v for k, v in s.items() if k != "citations"}
                | {"citations": {k: v for k, v in s["citations"].items() if k != "rows"}} for c, s in summary.items()}
    out_json["meta"] = {"items": len(items), "prereg_commit": prereg_commit(), "embedder": args.embedder,
                        "expected_alerts": expected_alerts(items), "api_calls": cache.api_calls,
                        "cache_hits": cache.hits}
    (RESULTS / f"{setup['results']}.json").write_text(json.dumps(out_json, indent=1, default=str) + "\n",
                                                      encoding="utf-8")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote {report}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

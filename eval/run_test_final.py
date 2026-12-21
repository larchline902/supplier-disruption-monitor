"""Final run on the test split (plan 6a). Runs once: replay() refuses the test split again as
soon as eval/results/test_final.md exists.

    uv run python eval/run_test_final.py --cache record   # needs ANTHROPIC_API_KEY

Prompts are frozen (docs/prompt-changelog.md). Two columns, both fixed before the run:
- full: the system as built, prompt v2, the whole pipeline (triage, linking, exposure,
  retrieval with the chosen threshold, Sonnet notes, case store). Writes data/runs/test_final/.
- minimal: the one-line prompt baseline, triage and linking only (no exposure or notes, which do
  not change the alert decision). Writes data/runs/test_final_minimal/.
Scored on the same metrics as dev (eval/README.md), against the checked labels. Writes
eval/results/test_final.md and test_final.json.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.check_citations import check_alerts, clause_texts  # noqa: E402
from eval.metrics import evaluate, load_windows  # noqa: E402
from eval.run_dev import budget_trips, cases_per_disruption, rows_from_run  # noqa: E402
from sdm.cache import CacheMode, ModelCache  # noqa: E402
from sdm.corpus import load_corpus, split_items  # noqa: E402
from sdm.mitigation import NoteMaker  # noqa: E402
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline  # noqa: E402
from sdm.replay import FINAL_RESULTS  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = {"full": RUNS_DIR / "test_final", "minimal": RUNS_DIR / "test_final_minimal"}


def _f(x, d=2, pct=False):
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.{d}f}"


def write_report(summary: dict, dev: dict | None, n_items: int, statuses: list[str]) -> list[str]:
    m = {p: summary[p]["metrics"] for p in ("minimal", "full")}
    dv = dev["full"]["metrics"] if dev else None
    lines = ["# Final run on the test split (plan 6a)", "",
             f"Test split, {n_items} items (D2 Suez blockage, D3 Texas winter storm, D5 rare-earth export controls, "
             f"their look-alikes and half the other distractors), labels `{', '.join(statuses)}`. Run once with the "
             "frozen prompts (`docs/prompt-changelog.md`); nothing was tuned on these items. Haiku 5.5 for triage "
             "and the exposure agent, Sonnet 5.5 for notes. `full` is the system as built (prompt v2, whole "
             "pipeline); `minimal` is the one-line prompt baseline, triage and linking only. Definitions: "
             "`eval/README.md`. The dev column repeats `eval/results/dev_v2.md` (full prompt) for comparison.", "",
             "| Metric | minimal (test) | full (test) | full (dev) |", "|---|---|---|---|"]

    def row(label, fn):
        dev_cell = fn(dv) if dv is not None else "n/a"
        try:
            lines.append(f"| {label} | {fn(m['minimal'])} | {fn(m['full'])} | {dev_cell} |")
        except (KeyError, TypeError):
            lines.append(f"| {label} | n/a | n/a | {dev_cell} |")

    def disruption(d, key, x):
        entry = x["alerting"]["disruptions"].get(d)
        return "n/a" if entry is None else _f(entry.get(key), d=0)

    row("Relevance precision", lambda x: _f(x["relevance"]["precision"]))
    row("Relevance recall", lambda x: _f(x["relevance"]["recall"]))
    row("Relevance F1", lambda x: _f(x["relevance"]["f1"]))
    row("Event type accuracy (relevant items)", lambda x: _f(x["event_type"]["accuracy"], pct=True))
    row("Severity exact", lambda x: _f(x["severity"]["exact"], pct=True))
    row("Severity within one", lambda x: _f(x["severity"]["within_one"], pct=True))
    row("Linking F1, all IDs", lambda x: _f(x["linking"]["all"]["f1"]))
    for d, label in (("D2", "Time to alert D2, Suez (days)"), ("D3", "Time to alert D3, Texas storm (days)")):
        row(label, lambda x, d=d: disruption(d, "time_to_alert_days", x))
    row("Warning time D5, rare earths (days)", lambda x: disruption("D5", "warning_time_days", x))
    row("Time to alert D1 (dev, days)", lambda x: disruption("D1", "time_to_alert_days", x))
    row("Warning time D4 (dev, days)", lambda x: disruption("D4", "warning_time_days", x))
    for d in ("D2", "D3", "D5"):
        row(f"Alerts on {d} items", lambda x, d=d: str(x["alerting"]["disruptions"].get(d, {}).get("alerts", "n/a")))
    row("False alarms (alerts on distractors)", lambda x: str(x["alerting"]["false_alarms"]["count"]))
    row("False alarms per 100 distractors", lambda x: _f(x["alerting"]["false_alarms"]["per_100_distractors"], d=1))
    row("USD per item, all models", lambda x: _f(x["cost"]["usd_per_item"], d=5))
    full = summary["full"]
    lines += ["",
              f"Full pipeline on test: {full['alerts']} alerts, cases opened per disruption "
              f"{', '.join(f'{d} {n}' for d, n in full['cases'].items()) or 'none'}, budget trips {full['budget_trips']}, "
              f"notes {full['citations']['notes']}, citations resolving {full['citations']['citations_resolved']} of "
              f"{full['citations']['citations']}, quotes matching {full['citations']['quotes_ok']} of "
              f"{full['citations']['options']}.",
              "",
              "False-alarm items: minimal " + (", ".join(m["minimal"]["alerting"]["false_alarms"]["items"]) or "none")
              + "; full " + (", ".join(m["full"]["alerting"]["false_alarms"]["items"]) or "none") + "."]
    for p in ("minimal", "full"):
        a = m[p]["alerting"]["disruptions"]
        firsts = "; ".join(f"{d} {a[d]['first_alert'] or 'none'} ({a[d]['first_alert_date'] or 'no alert'})"
                           for d in ("D2", "D3", "D5") if d in a)
        lines.append(f"First alert on the right entity, {p}: {firsts}.")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="record")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    if FINAL_RESULTS.exists():
        print(f"{FINAL_RESULTS.name} exists: the final run has happened. The test split stays closed.")
        return 1
    test = split_items(load_corpus(), "test")
    scored = {i.id: i for i in test}
    cache = ModelCache.for_split("test", args.cache)
    windows = load_windows()
    maker = NoteMaker.from_docs()
    configs = {"minimal": PipelineConfig(prompt="minimal", assess_exposure=False),
               "full": PipelineConfig(prompt="full", retrieve=maker.retrieve, write_note=maker.write_note)}
    clauses = clause_texts()
    summary = {}
    for name in ("minimal", "full"):
        alerts, _ = run_pipeline(test, cache, configs[name], OUT[name], final=True)
        summary[name] = {"metrics": evaluate(rows_from_run(OUT[name], scored), windows), "alerts": len(alerts),
                         "budget_trips": budget_trips(OUT[name]), "cases": cases_per_disruption(OUT[name], scored),
                         "citations": check_alerts(alerts, clauses)}
        print(f"{name}: {len(alerts)} alerts")
    dev_path = HERE / "results" / "dev_v2.json"
    dev = json.loads(dev_path.read_text(encoding="utf-8")) if dev_path.exists() else None
    statuses = sorted({i.label_status for i in test})
    lines = write_report(summary, dev, len(test), statuses)
    (HERE / "results" / "test_final.json").write_text(json.dumps(
        {p: {k: v for k, v in s.items() if k != "citations"} | {"citations": {k: v for k, v in s["citations"].items()
                                                                                 if k != "rows"}}
         for p, s in summary.items()}, indent=1, default=str) + "\n", encoding="utf-8")
    FINAL_RESULTS.write_text("\n".join(lines) + "\n", encoding="utf-8")  # closes the test split
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote {FINAL_RESULTS}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

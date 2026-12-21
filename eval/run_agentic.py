"""Agentic follow-up on dev (plan 5b): the pipeline with and without the follow-up step, from
the shared cache, compared on time to alert, warning time, false alarms and alerts.

    uv run python eval/run_agentic.py --cache record   # calls models on misses
    uv run python eval/run_agentic.py --cache replay   # zero API calls

Without follow-up: the v2 runs of eval/run_dev.py (data/runs/dev, data/runs/dev_minimal).
With follow-up: data/runs/dev_followup_<prompt>. Writes eval/agentic.md.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.metrics import evaluate, load_windows  # noqa: E402
from eval.run_dev import rows_from_run  # noqa: E402
from sdm.cache import CacheMode, ModelCache  # noqa: E402
from sdm.corpus import load_corpus, split_items  # noqa: E402
from sdm.mitigation import NoteMaker  # noqa: E402
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline  # noqa: E402
from sdm.triage import FEW_SHOT_URLS  # noqa: E402

HERE = Path(__file__).resolve().parent
BASE_DIRS = {"minimal": RUNS_DIR / "dev_minimal", "full": RUNS_DIR / "dev"}
TRIGGERS = ("narrow", "wide")


def followup_stats(out_dir: Path) -> dict:
    """How often the follow-up fired and how often it gave an answer (no error)."""
    followups = [json.loads(line)["result"].get("followup")
                 for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    fired = [f for f in followups if f]
    return {"fired": len(fired), "answered": sum(1 for f in fired if not f.get("error"))}


def summarise(metrics: dict) -> dict:
    a = metrics["alerting"]
    return {"time_to_alert_D1": a["disruptions"]["D1"]["time_to_alert_days"],
            "warning_time_D4": a["disruptions"]["D4"]["warning_time_days"],
            "alerts_D1": a["disruptions"]["D1"]["alerts"], "alerts_D4": a["disruptions"]["D4"]["alerts"],
            "false_alarms": a["false_alarms"]["count"], "per_100": a["false_alarms"]["per_100_distractors"],
            "relevance_f1": metrics["relevance"]["f1"], "usd_per_item": metrics["cost"]["usd_per_item"]}


def conclusion(rows_out: list[dict]) -> str:
    """One paragraph on whether the follow-up helps, from the numbers, for the frozen full prompt."""
    full = next(r for r in rows_out if r["prompt"] == "full")["runs"]
    base = full["without"]["summary"]
    better = []
    for trigger in TRIGGERS:
        s = full[trigger]["summary"]
        if (s["relevance_f1"], -s["false_alarms"]) > (base["relevance_f1"], -base["false_alarms"]):
            better.append(trigger)
    fired = ", ".join(f"{full[t]['fired']} item{'' if full[t]['fired'] == 1 else 's'} ({t})" for t in TRIGGERS)
    if not better:
        return (f"With the full prompt the follow-up fired on {fired} and did not improve relevance F1 or false "
                "alarms, so the frozen system runs without it (plan 5b keeps the step, the measurement decides "
                "whether it is on). The gain is measured, not assumed, and reported as is.")
    return (f"With the full prompt the follow-up fired on {fired}; the {', '.join(better)} trigger improved relevance F1 "
            "or false alarms on dev.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    dev = split_items(load_corpus(), "dev")
    scored = {i.id: i for i in dev if i.url not in FEW_SHOT_URLS}
    cache = ModelCache.for_split("dev", args.cache)
    windows = load_windows()
    rows_out = []
    for prompt in ("minimal", "full"):
        base = summarise(evaluate(rows_from_run(BASE_DIRS[prompt], scored), windows))
        runs = {"without": {"summary": base, "fired": 0, "answered": 0}}
        for trigger in TRIGGERS:
            maker = NoteMaker.from_docs()
            out = RUNS_DIR / (f"dev_followup_{prompt}" if trigger == "narrow" else f"dev_followup_{trigger}_{prompt}")
            run_pipeline(dev, cache, PipelineConfig(prompt=prompt, followup=True, followup_trigger=trigger,
                                                    retrieve=maker.retrieve, write_note=maker.write_note), out)
            runs[trigger] = {"summary": summarise(evaluate(rows_from_run(out, scored), windows)), **followup_stats(out)}
        rows_out.append({"prompt": prompt, "runs": runs})
    fmt = lambda x: "n/a" if x is None else str(x)  # noqa: E731
    lines = ["# Agentic follow-up on dev (plan 5b)", "",
             "When triage is unsure, an agent may call `related_items(entity_id, days_back=7)` (earlier items of this "
             "replay only, never later ones, never another split) inside `request_limit=4`, then revises relevance, "
             "severity and confidence. Two triggers: narrow (low confidence or an ambiguous company name) and wide "
             "(also medium confidence at severity 2 or 3, the items next to the alert threshold). Everything else is "
             "the evaluation v2 pipeline (`eval/results/dev_v2.md`); all runs come from the shared cache.", "",
             "| Prompt | Follow-up | Fired | Time to alert D1 | Warning time D4 | Alerts D1 / D4 | False alarms (per 100) "
             "| Relevance F1 | USD per item |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows_out:
        for label, run in r["runs"].items():
            s = run["summary"]
            lines.append(f"| {r['prompt']} | {label} | {run['fired']} | {fmt(s['time_to_alert_D1'])} | "
                         f"{fmt(s['warning_time_D4'])} | {s['alerts_D1']} / {s['alerts_D4']} | {s['false_alarms']} "
                         f"({s['per_100']:.1f}) | {s['relevance_f1']:.2f} | {s['usd_per_item']:.5f} |")
    lines += ["", conclusion(rows_out)]
    (HERE / "agentic.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "results" / "agentic.json").write_text(json.dumps(rows_out, indent=1) + "\n", encoding="utf-8")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}. Wrote eval/agentic.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

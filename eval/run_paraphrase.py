"""The paraphrase test (docs/robustness-plan.md section 2): does the alert decision survive new wording?

    uv run python eval/run_paraphrase.py --cache record   # needs ANTHROPIC_API_KEY; refuses once eval/paraphrase.md exists
    uv run python eval/run_paraphrase.py --cache replay   # zero API calls, always allowed

Every item of data/corpus/items.jsonl is rewritten twice by Sonnet (src/sdm/paraphrase.py: "a" plain,
"b" hard), checked for facts, and written to data/corpus/paraphrase.jsonl with the original labels.
Then triage and linking run on the rewrites with both frozen prompts (full v2.1 and minimal), the
steps that decide the alert; exposure and notes are left out, as in the minimal baseline. Runs go to
data/runs/paraphrase/<prompt>/, every call through data/cache/paraphrase.jsonl.

Test-origin rewrites are run: the prompts are frozen and nothing is tuned afterwards, and no test item
runs in its original wording. Scored per variant and per split of origin against the checked labels
and against the recorded original runs (data/runs/dev, dev_minimal, test_final, test_final_minimal).
Writes eval/results/paraphrase.json and eval/paraphrase.md.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eval.metrics import Row, evaluate, load_windows  # noqa: E402
from eval.run_dev import stop_on_api_errors, rows_from_run  # noqa: E402
from sdm import paraphrase  # noqa: E402
from sdm.cache import CacheMode, ModelCache  # noqa: E402
from sdm.corpus import Item, load_corpus, load_splits  # noqa: E402
from sdm.costs import PRICES_USD_PER_MTOK  # noqa: E402
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline  # noqa: E402
from sdm.triage import FEW_SHOT_URLS  # noqa: E402

HERE = Path(__file__).resolve().parent
REPORT = HERE / "paraphrase.md"
RESULTS_JSON = HERE / "results" / "paraphrase.json"
OUT = RUNS_DIR / "paraphrase"
ITEMS_OUT = paraphrase.OUT_PATH
CACHE_PATH = paraphrase.CACHE_PATH
PROMPTS = ("full", "minimal")
# The recorded runs of the original wording, per prompt and split (prompt v2.1 is "full").
ORIGINAL_RUNS = {("full", "dev"): RUNS_DIR / "dev", ("minimal", "dev"): RUNS_DIR / "dev_minimal",
                 ("full", "test"): RUNS_DIR / "test_final", ("minimal", "test"): RUNS_DIR / "test_final_minimal"}
RECORDED = {"dev": HERE / "results" / "dev_v2.json", "test": HERE / "results" / "test_final.json"}


class SpendLimit(RuntimeError):
    pass


class Spend:
    """Adds up the cost of the model calls of the whole run and stops it above max_usd."""

    def __init__(self, max_usd: float):
        self.max_usd, self.usd = max_usd, 0.0
        self.seen: set[str] = set()  # cache keys already counted (a rewrite's calls are reported once)

    def add(self, model: str, input_tokens: int, output_tokens: int, where: str) -> None:
        price_in, price_out = PRICES_USD_PER_MTOK[model]
        self.usd += (input_tokens * price_in + output_tokens * price_out) / 1e6
        if self.usd > self.max_usd:
            raise SpendLimit(f"Spend passed USD {self.max_usd:.2f} at {where}.")

    def on_record(self, record) -> None:
        for call in record.model_calls:
            self.add(call.model, call.usage.input_tokens, call.usage.output_tokens, record.item_id)


def make_rewrites(items: list[Item], cache: ModelCache, spend: Spend) -> tuple[list[Item], list[dict]]:
    """The rewrites that passed the fact check, and one line per dropped rewrite."""
    kept, dropped = [], []
    for item in sorted(items, key=lambda i: i.id):
        for style in paraphrase.STYLES:
            out = paraphrase.rewrite_item(item, style, cache)
            for call in out.calls:
                if call.key not in spend.seen:
                    spend.seen.add(call.key)
                    spend.add(call.model, call.usage.input_tokens, call.usage.output_tokens, f"{item.id}.{style}")
            if out.rewrite is not None:
                kept.append(paraphrase.as_item(item, style, out.rewrite))
            else:
                dropped.append({"id": f"{item.id}.{style}", "attempts": out.attempts, "missing": out.missing,
                                "error": out.error})
    return kept, dropped



def original_alerts(run_dir: Path) -> dict[str, bool]:
    """Alert decision per item ID in a recorded run."""
    out = {}
    for line in (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines():
        res = json.loads(line)["result"]
        out[res["item_id"]] = bool(res["alert"])
    return out


def split_of(item_id: str, splits: dict) -> str:
    origin = paraphrase.origin_id(item_id)
    return "dev" if origin in set(splits["dev"]) else "test"


def lookalike_rate(rows: list[Row], lookalike_of: dict[str, str]) -> dict:
    """False alarms on look-alike distractors only (splits.json lookalike_of), per 100."""
    look = [r for r in rows if paraphrase.origin_id(r.item_id) in lookalike_of]
    alarms = [r.item_id for r in look if r.alert]
    return {"lookalikes": len(look), "false_alarms": len(alarms), "items": alarms,
            "per_100": 100 * len(alarms) / len(look) if look else None}


def agreement(rows: list[Row], originals: dict[str, bool]) -> dict:
    """Share of rewrites whose alert decision equals the original item's in the recorded run."""
    pairs = [(r, originals[paraphrase.origin_id(r.item_id)]) for r in rows
             if paraphrase.origin_id(r.item_id) in originals]
    same = sum(r.alert == o for r, o in pairs)
    flips = [{"id": r.item_id, "original_alert": o, "rewrite_alert": r.alert} for r, o in pairs if r.alert != o]
    return {"items": len(pairs), "same": same, "share": same / len(pairs) if pairs else None, "flips": flips}


def timing(metrics: dict) -> dict[str, dict]:
    """Time to alert (sudden) or warning time (slow) per disruption, from evaluate()."""
    out = {}
    for d, e in metrics["alerting"]["disruptions"].items():
        key = "time_to_alert_days" if "time_to_alert_days" in e else "warning_time_days"
        out[d] = {"metric": key, "days": e.get(key), "first_alert": e.get("first_alert")}
    return out


def recorded_timing(prompt: str) -> dict[str, dict]:
    """The same per-disruption numbers from the recorded runs of the original wording."""
    out = {}
    for split, path in RECORDED.items():
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        out |= timing(data[prompt]["metrics"])
    return out


def _f(x, d=2, pct=False) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.{d}f}"


def write_report(summary: dict, dropped: list[dict], n_items: int, by_id: dict[str, Item],
                 originals: dict[str, Item]) -> list[str]:
    cells = [(p, v, s) for p in PROMPTS for v in paraphrase.STYLES for s in ("dev", "test")]
    lines = ["# The paraphrase test", "",
             f"Every one of the {n_items} corpus items rewritten twice by Sonnet 5.5 with the same facts "
             "(`src/sdm/paraphrase.py`): `a` plain, in another outlet's style; `b` hard, terse wire copy with the "
             "company or place named once, late. A checker asserted every date, number and name of the original "
             "in the rewrite; a failed rewrite was regenerated once, then dropped. Triage and linking ran on the "
             "rewrites with both frozen prompts (full v2.1 and minimal); exposure and notes do not change the alert "
             "and were left out. Scored against the original checked labels, per variant and split of origin; "
             "agreement compares each rewrite's alert decision with the original item's in the recorded run. "
             "Few-shot items are left out of every score, as elsewhere. Nothing was tuned afterwards.", "",
             f"Rewrites kept: {sum(1 for _ in by_id)} of {2 * n_items}; dropped after two attempts: {len(dropped)}"
             + (f" ({', '.join(d['id'] for d in dropped)})" if dropped else "") + ".", "",
             "| Metric | " + " | ".join(f"{p} {v} {s}" for p, v, s in cells) + " |", "|---|" + "---|" * len(cells)]

    def row(label, fn):
        out = []
        for c in cells:
            try:
                out.append(fn(summary[c]))
            except (KeyError, TypeError):
                out.append("n/a")
        lines.append(f"| {label} | " + " | ".join(out) + " |")

    row("Items scored", lambda x: str(x["n"]))
    row("Relevance F1", lambda x: _f(x["metrics"]["relevance"]["f1"]))
    row("Severity within one", lambda x: _f(x["metrics"]["severity"]["within_one"], pct=True))
    row("Linking F1, all IDs", lambda x: _f(x["metrics"]["linking"]["all"]["f1"]))
    row("False alarms per 100 look-alikes", lambda x: _f(x["lookalikes"]["per_100"], d=1))
    row("Alert agreement with the original run", lambda x: _f(x["agreement"]["share"], pct=True))
    row("Alert flips", lambda x: str(len(x["agreement"]["flips"])))
    lines += ["", "## Time to alert and warning time, recomputed on the rewrites", "",
              "Days per disruption over both splits, against the recorded runs of the original wording "
              "(time to alert for D1 to D3, warning time for D4 and D5).", "",
              "| Disruption | Metric | " + " | ".join(f"{p} original" if v == "orig" else f"{p} {v}"
                                                    for p in PROMPTS for v in ("orig", *paraphrase.STYLES)) + " |",
              "|---|---|" + "---|" * (len(PROMPTS) * 3)]
    timings = summary["timing"]
    for d in sorted({d for t in timings.values() for d in t}):
        metric = next(t[d]["metric"] for t in timings.values() if d in t)
        vals = [_f((timings.get((p, v)) or {}).get(d, {}).get("days"), d=0)
                for p in PROMPTS for v in ("orig", *paraphrase.STYLES)]
        lines.append(f"| {d} | {metric.replace('_days', '').replace('_', ' ')} | " + " | ".join(vals) + " |")
    flips = [(p, v, f) for p in PROMPTS for v in paraphrase.STYLES for s in ("dev", "test")
             for f in summary[(p, v, s)]["agreement"]["flips"]]
    lines += ["", f"## Every flipped alert decision ({len(flips)})", ""]
    if not flips:
        lines.append("None.")
    else:
        lines += ["| Rewrite | Prompt | Original | Rewrite | Original text | Rewritten text |", "|---|---|---|---|---|---|"]
        for p, v, f in sorted(flips, key=lambda x: (x[2]["id"], x[0])):
            o, r = originals[paraphrase.origin_id(f["id"])], by_id[f["id"]]
            cell = lambda i: f"{i.headline}. {i.summary}".replace("|", "/")  # noqa: E731
            lines.append(f"| {f['id']} | {p} | {'alert' if f['original_alert'] else 'no alert'} | "
                         f"{'alert' if f['rewrite_alert'] else 'no alert'} | {cell(o)} | {cell(r)} |")
    if dropped:
        lines += ["", "## Dropped rewrites", "", "| Rewrite | Attempts | Missing facts or error |", "|---|---|---|"]
        lines += [f"| {d['id']} | {d['attempts']} | {d['error'] or ', '.join(d['missing'])} |" for d in dropped]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    parser.add_argument("--max-usd", type=float, default=3.0, help="spend guard for the whole run")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    if REPORT.exists() and CacheMode(args.cache) is not CacheMode.REPLAY:
        print(f"{REPORT.name} exists: the paraphrase run has happened. Only --cache replay is allowed now.")
        return 1
    corpus = load_corpus()
    splits = load_splits()
    cache = ModelCache(CACHE_PATH, args.cache)
    spend = Spend(args.max_usd)
    rewrites, dropped = make_rewrites(corpus, cache, spend)
    if errors := [d for d in dropped if d["error"]]:
        print(f"{len(errors)} rewrites hit a model error (for example {errors[0]['id']}: {errors[0]['error'][:90]}); "
              "nothing written. Fix the key and run again: the calls that worked are cached.")
        return 1
    paraphrase.write_items(rewrites, ITEMS_OUT)
    print(f"{len(rewrites)} rewrites kept, {len(dropped)} dropped")
    originals = {i.id: i for i in corpus}
    scored = {i.id: i for i in rewrites if originals[paraphrase.origin_id(i.id)].url not in FEW_SHOT_URLS}
    windows = load_windows()
    summary: dict = {"timing": {}}
    for prompt in PROMPTS:
        out = OUT / prompt
        run_pipeline(rewrites, cache, PipelineConfig(prompt=prompt, assess_exposure=False), out,
                     on_record=spend.on_record)
        if stop_on_api_errors(out, f"the paraphrase run ({prompt})"):
            return 1
        rows = rows_from_run(out, scored)
        recorded = {}
        for split in ("dev", "test"):
            recorded |= original_alerts(ORIGINAL_RUNS[(prompt, split)])
        summary["timing"][(prompt, "orig")] = recorded_timing(prompt)
        for style in paraphrase.STYLES:
            mine = [r for r in rows if r.item_id.endswith(f".{style}")]
            summary["timing"][(prompt, style)] = timing(evaluate(mine, windows))
            for split in ("dev", "test"):
                part = [r for r in mine if split_of(r.item_id, splits) == split]
                summary[(prompt, style, split)] = {"n": len(part), "metrics": evaluate(part, windows),
                                                   "lookalikes": lookalike_rate(part, splits["lookalike_of"]),
                                                   "agreement": agreement(part, recorded)}
        print(f"{prompt}: done")
    lines = write_report(summary, dropped, len(corpus), {i.id: i for i in rewrites}, originals)
    RESULTS_JSON.write_text(json.dumps(
        {"items": len(corpus), "rewrites": len(rewrites), "dropped": dropped, "usd": spend.usd,
         "api_calls": cache.api_calls, "cache_hits": cache.hits,
         "cells": {" ".join(k): v for k, v in summary.items() if k != "timing"},
         "timing": {" ".join(k): v for k, v in summary["timing"].items()}}, indent=1, default=str) + "\n",
        encoding="utf-8")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"API calls {cache.api_calls}, cache hits {cache.hits}, USD {spend.usd:.3f}. Wrote {REPORT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

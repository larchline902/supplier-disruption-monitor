"""Run triage over the dev split through the replay loop and score it.

    uv run python eval/run_triage_eval.py --cache record   # needs ANTHROPIC_API_KEY on misses
    uv run python eval/run_triage_eval.py --cache replay   # zero API calls

Writes eval/results/triage_<prompt>_<model>_<date>.json and refreshes eval/results/README.md.
Only the dev split: the test split is refused by replay().
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv  # noqa: E402

from eval.metrics import PRICES_USD_PER_MTOK, Row, evaluate  # noqa: E402
from sdm.cache import CacheMode, ModelCache, Usage  # noqa: E402
from sdm.company import default_company  # noqa: E402
from sdm.corpus import Item, load_corpus, split_items  # noqa: E402
from sdm.replay import ReplayRecord, replay  # noqa: E402
from sdm.triage import FEW_SHOT_URLS, MODEL, Triage, link_triage, triage  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parent / "results"
PROMPTS = ("minimal", "full")


class SpendLimit(RuntimeError):
    pass


def model_slug(model: str) -> str:
    return model.split(":", 1)[-1]


def run_prompt(prompt: str, items: list[Item], cache: ModelCache, max_usd: float) -> list[ReplayRecord]:
    spent = 0.0

    def guard(record: ReplayRecord) -> None:
        nonlocal spent
        for call in record.model_calls:
            price_in, price_out = PRICES_USD_PER_MTOK[call.model]
            spent += (call.usage.input_tokens * price_in + call.usage.output_tokens * price_out) / 1e6
        if spent > max_usd:
            raise SpendLimit(f"Spend for prompt {prompt} passed USD {max_usd:.2f} at {record.item_id}.")
        print(f"  {record.item_id} {record.date} {record.output.get('is_relevant')} "
              f"sev={record.output.get('severity')}", flush=True)

    return replay(items, lambda item, state: triage(item, prompt), cache, on_record=guard)


def rows_from(records: list[ReplayRecord], items: dict[str, Item]) -> list[Row]:
    company = default_company()
    rows = []
    for rec in records:
        item = items[rec.item_id]
        t = Triage.model_validate(rec.output)
        usage: dict[str, Usage] = {}
        for call in rec.model_calls:
            usage[call.model] = usage.get(call.model, Usage()) + call.usage
        rows.append(Row(item_id=item.id, date=item.date, gold=item.labels, triage=t,
                        links=link_triage(t, company), usage_by_model=usage, latency_ms=rec.latency_ms))
    return rows


def write_result(prompt: str, run_date: str, items: list[Item], excluded: list[str],
                 records: list[ReplayRecord], rows: list[Row], cache_mode: str) -> Path:
    statuses = sorted({i.label_status for i in items})
    result = {
        "prompt": prompt, "model": MODEL, "date": run_date, "split": "dev",
        "cache_mode": cache_mode, "label_status": statuses, "n_items": len(rows),
        "excluded_few_shot": excluded,
        "metrics": evaluate(rows),
        "items": [{"item_id": r.item_id, "date": r.date.isoformat(), "triage": rec.output,
                   "links": r.links.model_dump(), "alert": r.alert,
                   "gold": r.gold.model_dump(mode="json")}
                  for r, rec in zip(rows, records, strict=True)],
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"triage_{prompt}_{model_slug(MODEL)}_{run_date}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _fmt(x: float | None, pct: bool = False, digits: int = 2) -> str:
    if x is None:
        return "n/a"
    return f"{100 * x:.0f}%" if pct else f"{x:.{digits}f}"


def _days(x: int | None) -> str:
    return "n/a" if x is None else str(x)


def write_table(results_dir: Path = RESULTS_DIR) -> Path:
    """Markdown table of the latest result per (prompt, model) in results_dir."""
    latest: dict[tuple[str, str], dict] = {}
    for path in sorted(results_dir.glob("triage_*.json")):
        res = json.loads(path.read_text(encoding="utf-8"))
        latest[(res["prompt"], res["model"])] = res
    lines = [
        "# Triage results on dev",
        "",
        "Latest run per prompt and model, from the JSON files in this folder, triage and linking only "
        "(the whole pipeline is in `dev_v1.md` and `dev_v2.md`). Labels are `checked` by an independent "
        "second pass, not yet verified by students. `full` is prompt v2, `full_v1` the prompt before "
        "tuning (`docs/prompt-changelog.md`). Definitions: `eval/README.md`.",
        "",
        "| Prompt | Model | Date | Items | Relevance F1 | Event type acc. | Severity within one | "
        "Linking F1 | False alarms per 100 distractors | Time to alert D1 (days) | Warning time D4 (days) | "
        "Tokens per item | USD per item |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for (prompt, model), res in sorted(latest.items()):
        m = res["metrics"]
        dis = m["alerting"]["disruptions"]
        lines.append(" | ".join([
            f"| {prompt}", model_slug(model), res["date"], str(res["n_items"]),
            _fmt(m["relevance"]["f1"]), _fmt(m["event_type"]["accuracy"], pct=True),
            _fmt(m["severity"]["within_one"], pct=True), _fmt(m["linking"]["all"]["f1"]),
            _fmt(m["alerting"]["false_alarms"]["per_100_distractors"], digits=1),
            _days(dis.get("D1", {}).get("time_to_alert_days")),
            _days(dis.get("D4", {}).get("warning_time_days")),
            _fmt(m["cost"]["tokens_per_item"], digits=0),
            _fmt(m["cost"]["usd_per_item"], digits=5) + " |",
        ]))
    path = results_dir / "README.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="record")
    parser.add_argument("--prompt", choices=[*PROMPTS, "full_v1", "both"], default="both")
    parser.add_argument("--max-usd", type=float, default=2.0, help="spend guard per prompt")
    parser.add_argument("--date", default=date.today().isoformat(), help="date in the file name")
    args = parser.parse_args(argv)

    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    load_dotenv()
    corpus = load_corpus()
    dev = [i for i in split_items(corpus, "dev") if i.labels is not None]
    excluded = sorted(i.id for i in dev if i.url in FEW_SHOT_URLS)
    scored = [i for i in dev if i.url not in FEW_SHOT_URLS]
    by_id = {i.id: i for i in scored}
    print(f"dev: {len(scored)} items scored, {len(excluded)} few-shot items left out: {excluded}")

    cache = ModelCache.for_split("dev", args.cache)
    for prompt in PROMPTS if args.prompt == "both" else (args.prompt,):
        print(f"prompt {prompt}, cache {args.cache}")
        records = run_prompt(prompt, scored, cache, args.max_usd)
        rows = rows_from(records, by_id)
        path = write_result(prompt, args.date, scored, excluded, records, rows, args.cache)
        print(f"wrote {path.relative_to(RESULTS_DIR.parent.parent)}")
    print(f"API calls this run: {cache.api_calls}, cache hits: {cache.hits}")
    print(f"wrote {write_table().relative_to(RESULTS_DIR.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

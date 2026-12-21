"""Command line: uv run sdm <command>.

    sdm run-item --url URL --headline TEXT --date YYYY-MM-DD --summary TEXT [--source NAME]
    sdm demo

run-item turns one pasted news item into a live corpus item (data/corpus/live_items.jsonl,
ID LV-nnn) and runs it through the pipeline. It is the live demo and the fallback if a
replay is not accepted (plan 2b). The evaluation corpus and its splits are not touched: a URL
already in the corpus is refused. The case store and the alert counter persist in
data/runs/live/state.json, so live alerts and cases keep counting across calls. The item is
added to the live corpus only after its run finished, so a failed run can be retried as is.
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from sdm.cache import CACHE_DIR, CacheMode, ModelCache
from sdm.cases import CaseStore
from sdm.company import default_company
from sdm.corpus import ITEMS_PATH, LIVE_PATH, MAX_SUMMARY_WORDS, Item, load_corpus, validate_item, word_count
from sdm.pipeline import RUNS_DIR, PipelineConfig, run_pipeline
from sdm.paths import ROOT
from sdm.providers import selected_provider
from sdm.replay import ReplayRecord


def load_live(path: Path = LIVE_PATH) -> list[Item]:
    if not path.exists():
        return []
    return [Item.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


LIVE_STATE = "state.json"


def load_live_state(live_dir: Path) -> dict:
    """The case store and alert counter left by earlier run-item calls; empty on the first call."""
    path = live_dir / LIVE_STATE
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"n_alerts": data["n_alerts"], "cases": CaseStore.model_validate(data["cases"])}


def save_live_state(live_dir: Path, state: dict) -> None:
    live_dir.mkdir(parents=True, exist_ok=True)
    data = {"n_alerts": state.get("n_alerts", 0),
            "cases": state.get("cases", CaseStore()).model_dump(mode="json")}
    (live_dir / LIVE_STATE).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def make_live_item(url: str, headline: str, day: str, summary: str, source: str,
                   existing: list[Item], corpus: list[Item] | None = None) -> Item | str:
    """Build the next LV item, or return a message saying what is wrong with the input.
    corpus is the evaluation corpus (default data/corpus/items.jsonl); its items, test split
    included, run only through the replay, never through run-item."""
    try:
        parsed = date.fromisoformat(day)
    except ValueError:
        return f"--date must be YYYY-MM-DD, got {day!r}"
    if word_count(summary) > MAX_SUMMARY_WORDS:
        return f"--summary has {word_count(summary)} words; write at most {MAX_SUMMARY_WORDS} in your own words"
    if any(i.url == url for i in existing):
        return f"{url} is already a live item"
    corpus = load_corpus(ITEMS_PATH) if corpus is None else corpus
    known = next((i for i in corpus if i.url == url), None)
    if known is not None:
        return f"{url} is already corpus item {known.id}; run-item takes new news only"
    item = Item(id=f"LV-{len(existing) + 1:03d}", date=parsed, source=source, url=url, headline=headline,
                summary=summary, disruption_id="live", labels=None, notes="Added with sdm run-item.")
    problems = [p for p in validate_item(item, default_company()) if "outside" not in p]
    return "; ".join(problems) if problems else item


class LiveTriageError(RuntimeError):
    """The provider could not classify the new article."""


def require_triage(record: ReplayRecord) -> None:
    error = record.output["triage"]["error"]
    if error:
        reason = error.partition(" (")[0]
        raise LiveTriageError(f"First read failed ({reason}). Check the selected provider, API key and quota, then retry.")


def run_item(args: argparse.Namespace) -> int:
    existing = load_live(args.live_path)
    item = make_live_item(args.url, args.headline, args.date, args.summary, args.source, existing)
    if isinstance(item, str):
        print(f"Not added: {item}")
        return 2
    try:
        provider = selected_provider()
    except ValueError as error:
        print(f"Not added: {error}")
        return 2
    cache = ModelCache(args.cache_dir / "live.jsonl", args.cache, model_override=provider.model)
    live_dir = args.runs_dir / "live"
    state = load_live_state(live_dir)
    out = live_dir / item.id
    config = PipelineConfig(prompt=args.prompt)
    if not args.no_notes:
        from sdm.mitigation import NoteMaker

        maker = NoteMaker.from_docs()
        config.retrieve, config.write_note = maker.retrieve, maker.write_note
    try:
        alerts, _ = run_pipeline([item], cache, config, out, state=state, on_record=require_triage)
    except LiveTriageError as error:
        print(f"Not added: {error}")
        return 1
    # Only now, after the run finished: a failed run leaves no item and no state behind.
    save_live_state(live_dir, state)
    args.live_path.parent.mkdir(parents=True, exist_ok=True)
    with open(args.live_path, "a", encoding="utf-8") as f:
        f.write(item.model_dump_json() + "\n")
    print(f"{item.id} added and run: {'ALERT' if alerts else 'no alert'}; output in {out}")
    for alert in alerts:
        t = alert["triage"]
        print(f"  {alert['alert_id']}: {t['event_type']} severity {t['severity']}, linked "
              f"{alert['linked_ids']}, case {alert['case_id']}, cost USD {alert['cost_usd']:.4f}")
    return 0


def demo(args: argparse.Namespace) -> int:
    from sdm.demo import run_demo

    return run_demo(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdm", description="Supplier disruption monitor.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run-item", help="add one news item and run it through the pipeline")
    p.add_argument("--url", required=True)
    p.add_argument("--headline", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--summary", required=True, help=f"own words, at most {MAX_SUMMARY_WORDS} words")
    p.add_argument("--source", default="Pasted by hand")
    p.add_argument("--prompt", choices=["minimal", "full"], default="full")
    p.add_argument("--cache", choices=[m.value for m in CacheMode], default="record")
    p.add_argument("--no-notes", action="store_true", help="skip retrieval and the mitigation note")
    p.add_argument("--live-path", type=Path, default=LIVE_PATH, help=argparse.SUPPRESS)
    p.add_argument("--cache-dir", type=Path, default=CACHE_DIR, help=argparse.SUPPRESS)
    p.add_argument("--runs-dir", type=Path, default=RUNS_DIR, help=argparse.SUPPRESS)
    p.set_defaults(func=run_item)
    d = sub.add_parser("demo", help="replay D1 and D4 from the committed cache, no API key needed")
    d.set_defaults(func=demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

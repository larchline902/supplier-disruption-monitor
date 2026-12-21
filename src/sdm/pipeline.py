"""The workflow (plan 2a): triage, link, exposure, retrieval, note and case store, per item,
through the replay loop and the model cache.

    uv run python -m sdm.pipeline --split dev --cache replay

Writes <out>/alerts.jsonl (one line per alert), <out>/items.jsonl (one line per item, the
per-item log), <out>/results.jsonl (the full step output per item, for evaluation) and
<out>/cases.json. Nothing is sent or ordered: alerts wait for a human.
"""
import argparse
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from pydantic_ai import Agent

from sdm.agent import Assessment, assess, mcp_agent
from sdm.cache import CacheMode, ModelCache, Usage
from sdm.cases import CaseStore
from sdm.company import default_company
from sdm.corpus import Item, SignalStage, load_corpus, split_items
from sdm.costs import cost_usd
from sdm.followup import History, follow_up, needs_followup
from sdm.followup import apply as apply_revision
from sdm.paths import DATA_DIR
from sdm.replay import ReplayRecord, replay
from sdm.triage import Triage, TriageLinks, is_alert, link_triage, triage

RUNS_DIR = DATA_DIR / "runs"

# retrieve(item, triage, links) -> list of source dicts; note(item, triage, links, assessment,
# sources) -> note dict or None. Both are optional so the pipeline runs before they exist.
Retriever = Callable[[Item, Triage, TriageLinks], list[dict]]
NoteWriter = Callable[[Item, Triage, TriageLinks, Assessment | None, list[dict]], dict | None]
# exposure_agent(event_text) -> the exposure agent for that item; None means the in-process agent.
ExposureAgent = Callable[[str], Agent]


class PipelineConfig(BaseModel, arbitrary_types_allowed=True):
    prompt: str = "full"
    assess_exposure: bool = True
    followup: bool = False  # agentic follow-up (plan 5b) for uncertain triage
    followup_trigger: str = "narrow"  # see followup.needs_followup
    retrieve: Retriever | None = None
    write_note: NoteWriter | None = None
    exposure_agent: ExposureAgent | None = None  # e.g. the agent over MCP (plan 5c)
    # Cache variant of the exposure agent's runs: "mcp" for the agent over MCP, so its outputs and
    # the in-process agent's never replay for each other.
    exposure_variant: str = ""


class ItemResult(BaseModel):
    """What the pipeline concluded for one item (the step output in the replay record)."""

    item_id: str
    date: str
    triage: Triage
    links: TriageLinks
    alert: bool
    alert_id: str | None = None
    case_id: str | None = None
    case_action: str | None = None
    closed_cases: list[str] = Field(default_factory=list)
    followup: dict | None = None
    assessment: Assessment | None = None
    sources: list[dict] = Field(default_factory=list)
    note: dict | None = None


def make_step(config: PipelineConfig) -> Callable[[Item, dict], ItemResult]:
    """Build the per-item step for replay(). state["cases"] holds the CaseStore."""
    company = default_company()

    def step(item: Item, state: dict) -> ItemResult:
        cases: CaseStore = state.setdefault("cases", CaseStore())
        history: History = state.setdefault("history", History())
        t = triage(item, config.prompt)
        links = link_triage(t, company)
        revision = None
        if config.followup and needs_followup(t, links, config.followup_trigger):
            revision = follow_up(history, item, t, links)
            t = apply_revision(t, revision)
        history.add(item, links.entity_ids if t.is_relevant else set())
        result = ItemResult(item_id=item.id, date=item.date.isoformat(), triage=t, links=links,
                            alert=is_alert(t, links), followup=revision.model_dump() if revision else None)
        recovery = t.is_relevant and t.signal_stage is SignalStage.RECOVERY and bool(links.entity_ids)
        if result.alert:
            # The alert definition (decisions.md section 8) applies to recovery items too; such an
            # alert updates its case, which the recovery then closes.
            state["n_alerts"] = state.get("n_alerts", 0) + 1
            result.alert_id = f"ALERT-{state['n_alerts']:04d}"
            case, action = cases.on_alert(result.alert_id, item.id, item.date, links.entity_ids,
                                          t.severity, t.signal_stage.value)
            result.case_id, result.case_action = case.case_id, action
        if recovery:
            result.closed_cases = [c.case_id for c in cases.on_recovery(item.id, item.date, links.entity_ids)]
        if not result.alert:
            return result
        if config.assess_exposure:
            text = item.as_text()
            agent = config.exposure_agent(text) if config.exposure_agent else None
            result.assessment = assess(text, company=company, exposure_agent=agent, variant=config.exposure_variant)
        if config.retrieve:
            result.sources = config.retrieve(item, t, links)
        if config.write_note:
            result.note = config.write_note(item, t, links, result.assessment, result.sources)
        return result

    return step


def alert_line(result: ItemResult, record: ReplayRecord) -> dict:
    """One alerts.jsonl line, in the schema of plan 2a."""
    exposure = None
    if result.assessment is not None:
        exposure = {"request": result.assessment.request.model_dump(mode="json") if result.assessment.request else None,
                    "report": result.assessment.report.model_dump(mode="json") if result.assessment.report else None,
                    "flags": result.assessment.flags}
    return {
        "alert_id": result.alert_id, "item_id": result.item_id, "date": result.date,
        "triage": result.triage.model_dump(mode="json"),
        "linked_ids": {"supplier_ids": result.links.supplier_ids, "site_ids": result.links.site_ids,
                       "lane_ids": result.links.lane_ids},
        "exposure": exposure, "case_id": result.case_id, "note": result.note, "sources": result.sources,
        "tool_calls": [t.model_dump() for t in record.tool_calls],
        "model_calls": [c.model_dump() for c in record.model_calls],
        "cost_usd": round(sum(cost_usd(c.model, c.usage) for c in record.model_calls), 6),
    }


def item_flags(result: ItemResult) -> list[str]:
    """Everything a person should look at for this item: triage error, exposure flags, note error."""
    flags = [result.triage.error] if result.triage.error else []
    if result.assessment is not None:
        flags += [f"exposure: {f}" for f in result.assessment.flags]
    if result.note and result.note.get("error"):
        flags.append(f"note: {result.note['error']}")
    return flags


def item_line(result: ItemResult, record: ReplayRecord) -> dict:
    """One items.jsonl line: the per-item log."""
    usage = sum((c.usage for c in record.model_calls), Usage())
    return {
        "item_id": result.item_id, "date": result.date, "alert": result.alert, "alert_id": result.alert_id,
        "is_relevant": result.triage.is_relevant, "event_type": result.triage.event_type,
        "severity": result.triage.severity, "signal_stage": result.triage.signal_stage,
        "confidence": result.triage.confidence, "linked_ids": sorted(result.links.entity_ids),
        "link_notes": result.links.notes, "case_id": result.case_id, "case_action": result.case_action,
        "closed_cases": result.closed_cases, "flags": item_flags(result),
        "followup": result.followup,
        "model_calls": len(record.model_calls), "tool_calls": len(record.tool_calls),
        "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
        "cost_usd": round(sum(cost_usd(c.model, c.usage) for c in record.model_calls), 6),
        "latency_ms": record.latency_ms,
    }


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def run_pipeline(items: list[Item], cache: ModelCache, config: PipelineConfig, out_dir: Path,
                 state: dict | None = None, **replay_kwargs: Any) -> tuple[list[dict], CaseStore]:
    """Replay items through the pipeline and write alerts.jsonl, items.jsonl and cases.json.

    state carries the case store ("cases") and the alert counter ("n_alerts") in from an earlier
    run, as sdm run-item does; it is updated in place. None starts empty.
    """
    state = {} if state is None else state
    records = replay(items, make_step(config), cache, state, **replay_kwargs)
    results = [ItemResult.model_validate(r.output) for r in records]
    alerts = [alert_line(res, rec) for res, rec in zip(results, records, strict=True) if res.alert]
    write_jsonl(out_dir / "alerts.jsonl", alerts)
    write_jsonl(out_dir / "items.jsonl", [item_line(res, rec) for res, rec in zip(results, records, strict=True)])
    write_jsonl(out_dir / "results.jsonl", [{"result": res.model_dump(mode="json"),
                                             "model_calls": [c.model_dump() for c in rec.model_calls],
                                             "latency_ms": rec.latency_ms}
                                            for res, rec in zip(results, records, strict=True)])
    cases: CaseStore = state.get("cases", CaseStore())
    (out_dir / "cases.json").write_text(cases.model_dump_json(indent=1) + "\n", encoding="utf-8")
    return alerts, cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the pipeline over a split through the replay loop.")
    parser.add_argument("--split", choices=["dev"], default="dev", help="the test split runs only in the final run")
    parser.add_argument("--cache", choices=[m.value for m in CacheMode], default="replay")
    parser.add_argument("--prompt", choices=["minimal", "full"], default="full")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--no-exposure", action="store_true")
    parser.add_argument("--followup", action="store_true", help="agentic follow-up for uncertain triage")
    parser.add_argument("--notes", action="store_true", help="retrieve clauses and draft a mitigation note per alert")
    parser.add_argument("--embedder", choices=["hash", "fastembed"], default="hash",
                        help="retrieval embedder for --notes; fastembed needs scripts/build_index.py first")
    parser.add_argument("--mcp", action="store_true", help="the exposure agent uses the tools over MCP (stdio)")
    args = parser.parse_args(argv)
    os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
    from dotenv import load_dotenv

    load_dotenv()
    items = split_items(load_corpus(), args.split)
    cache = ModelCache.for_split(args.split, args.cache)
    config = PipelineConfig(prompt=args.prompt, assess_exposure=not args.no_exposure, followup=args.followup,
                            exposure_agent=(lambda _text: mcp_agent()) if args.mcp else None,
                            exposure_variant="mcp" if args.mcp else "")
    if args.notes:
        from sdm.mitigation import NoteMaker

        maker = NoteMaker.from_docs(embedder=args.embedder)
        config.retrieve, config.write_note = maker.retrieve, maker.write_note
    out = args.out or RUNS_DIR / args.split
    alerts, cases = run_pipeline(items, cache, config, out)
    print(f"{len(items)} items, {len(alerts)} alerts, {len(cases.cases)} cases; API calls {cache.api_calls}, "
          f"cache hits {cache.hits}. Wrote {out}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

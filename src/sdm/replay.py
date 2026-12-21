"""The replay loop: the only place that walks news items in date order.

A step is any callable step(item, state) -> output. It calls models through
sdm.cache.cached_run, so replay can record the model calls, tool calls, usage and latency
of every item without the step returning them.
"""
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from sdm.cache import CallRecord, ModelCache, ToolCall, Usage, collect_calls, use_cache
from sdm.corpus import SPLITS_PATH, Item, load_splits
from sdm.paths import ROOT

FINAL_RESULTS = ROOT / "eval" / "results" / "test_final.md"

Step = Callable[[Item, dict], Any]


class TestSplitGuard(RuntimeError):
    """Raised when the test split would be run outside the one final run."""

    __test__ = False  # not a pytest test class


class ModelCallSummary(BaseModel):
    model: str
    key: str
    usage: Usage
    latency_ms: int


class ReplayRecord(BaseModel):
    item_id: str
    date: str
    output: Any
    model_calls: list[ModelCallSummary]
    tool_calls: list[ToolCall]
    usage: Usage
    latency_ms: int


def _test_ids(splits: dict | None, splits_path: Path) -> set[str]:
    """The test-split item IDs. Without them the guard cannot work, so a missing splits file or
    test list is an error, never an empty test split."""
    if splits is None:
        if not splits_path.exists():
            raise TestSplitGuard(f"No splits file at {splits_path}, so the test-split guard cannot tell test "
                                 "items apart. Restore it, or pass splits= for items outside the corpus.")
        splits = load_splits(splits_path)
    if "test" not in splits:
        raise TestSplitGuard("The splits have no test list, so the test-split guard cannot tell test items "
                             "apart. Pass splits={'test': []} for items outside the corpus.")
    return set(splits["test"])


def check_test_guard(items: list[Item], *, final: bool, splits: dict | None = None,
                     splits_path: Path = SPLITS_PATH, final_marker: Path = FINAL_RESULTS) -> None:
    """Refuse test-split items unless this is the one final run and it has not happened yet."""
    hits = sorted({i.id for i in items} & _test_ids(splits, splits_path))
    if not hits:
        return
    if not final:
        raise TestSplitGuard(f"{len(hits)} items are in the test split (e.g. {hits[0]}). The test "
                             "split runs once, with final=True, on the day in docs/plan.md.")
    if final_marker.exists():
        raise TestSplitGuard(f"{final_marker} exists: the final test run has already been done.")


def _as_json(output: Any) -> Any:
    if isinstance(output, BaseModel):
        return output.model_dump(mode="json")
    return output


def _record(item: Item, output: Any, calls: list[CallRecord]) -> ReplayRecord:
    usage = sum((c.usage for c in calls), Usage())
    return ReplayRecord(
        item_id=item.id, date=item.date.isoformat(), output=_as_json(output),
        model_calls=[ModelCallSummary(model=c.model, key=c.key, usage=c.usage, latency_ms=c.latency_ms)
                     for c in calls],
        tool_calls=[t for c in calls for t in c.tool_calls],
        usage=usage, latency_ms=sum(c.latency_ms for c in calls))


def replay(items: list[Item], step: Step, cache: ModelCache, state: dict | None = None, *,
           final: bool = False, splits: dict | None = None, splits_path: Path = SPLITS_PATH,
           final_marker: Path = FINAL_RESULTS,
           on_record: Callable[[ReplayRecord], None] | None = None) -> list[ReplayRecord]:
    """Run step over items in date order (then by ID) and return one record per item.

    state is passed to every step and can carry memory across items (the case store later).
    on_record is called after each item, for progress output or a spend guard.
    """
    check_test_guard(items, final=final, splits=splits, splits_path=splits_path,
                     final_marker=final_marker)
    state = {} if state is None else state
    records = []
    with use_cache(cache):
        for item in sorted(items, key=lambda i: (i.date, i.id)):
            with collect_calls() as calls:
                output = step(item, state)
            record = _record(item, output, calls)
            records.append(record)
            if on_record is not None:
                on_record(record)
    return records

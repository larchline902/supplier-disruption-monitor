"""News corpus: item and label models, loader, validator and the dev/test split.

Format: docs/corpus.md. Label fields: docs/labelling-guide.md. Enums: docs/decisions.md.
"""
import json
import re
from collections import Counter
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from sdm.company import Company
from sdm.paths import DATA_DIR

CORPUS_DIR = DATA_DIR / "corpus"
ITEMS_PATH = CORPUS_DIR / "items.jsonl"
LIVE_PATH = CORPUS_DIR / "live_items.jsonl"
# The blind window of autumn 2025 (docs/robustness-plan.md section 1): D6, D7 and BX distractors.
BLIND_PATH = CORPUS_DIR / "blind.jsonl"
SPLITS_PATH = CORPUS_DIR / "splits.json"

AS_OF = date(2026, 10, 27)
EARLIEST = date(2020, 1, 1)
MAX_SUMMARY_WORDS = 80

# live, adversarial: not in the eval corpus; D6, D7: the blind window only (blind.jsonl)
DisruptionId = Literal["D1", "D2", "D3", "D4", "D5", "D6", "D7", "distractor", "live", "adversarial"]
DISRUPTIONS = ("D1", "D2", "D3", "D4", "D5")
BLIND_DISRUPTIONS = ("D6", "D7")
DEV_DISRUPTIONS = ("D1", "D4")
TEST_DISRUPTIONS = ("D2", "D3", "D5")


class EventType(StrEnum):
    SITE_INCIDENT = "site_incident"
    NATURAL_HAZARD = "natural_hazard"
    LOGISTICS = "logistics"
    TRADE_POLICY = "trade_policy"
    LABOUR = "labour"
    FINANCIAL = "financial"
    CYBER = "cyber"
    OTHER = "other"


class SignalStage(StrEnum):
    EARLY = "early"
    CONFIRMATION = "confirmation"
    IMPACT = "impact"
    RECOVERY = "recovery"
    NONE = "none"


class Labels(BaseModel):
    is_relevant: bool
    event_type: EventType | None = None
    severity: int | None = Field(default=None, ge=1, le=5)
    supplier_ids: list[str] = Field(default_factory=list)
    site_ids: list[str] = Field(default_factory=list)
    lane_ids: list[str] = Field(default_factory=list)
    commodities: list[str] = Field(default_factory=list)
    disruption_id: DisruptionId
    signal_stage: SignalStage

    @property
    def entity_ids(self) -> set[str]:
        return {*self.supplier_ids, *self.site_ids, *self.lane_ids}


class Item(BaseModel):
    id: str
    date: date
    source: str
    url: str
    headline: str
    summary: str
    disruption_id: DisruptionId
    labels: Labels | None = None
    label_status: Literal["draft", "checked", "verified"] = "draft"
    notes: str = ""

    def as_text(self) -> str:
        """The text a model sees for this item. Labels and notes are never included."""
        return f"Date: {self.date.isoformat()}\nSource: {self.source}\nHeadline: {self.headline}\n{self.summary}"


def load_corpus(path: Path = ITEMS_PATH) -> list[Item]:
    """Read items.jsonl. Raises on a line that is not a valid item."""
    items = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    items.append(Item.model_validate_json(line))
                except ValueError as err:
                    raise ValueError(f"{path.name} line {n}: {err}") from err
    return items


def write_corpus(items: list[Item], path: Path = ITEMS_PATH) -> None:
    """Write items sorted by ID, one JSON object per line."""
    with open(path, "w", encoding="utf-8") as f:
        for item in sorted(items, key=lambda i: i.id):
            f.write(item.model_dump_json(exclude_none=False) + "\n")


def _id_pattern(disruption_id: str, blind: bool = False) -> re.Pattern[str]:
    """Distractors are DX- in the corpus and BX- in the blind window; D6 and D7 exist only there."""
    prefix = {"distractor": "BX" if blind else "DX", "live": "LV", "adversarial": "AD"}.get(disruption_id, disruption_id)
    if disruption_id in BLIND_DISRUPTIONS and not blind:
        prefix = "(?!)"  # never matches: D6 and D7 belong to blind.jsonl
    return re.compile(rf"^{prefix}-\d{{3}}$")


def word_count(text: str) -> int:
    return len(text.split())


def validate_item(item: Item, company: Company, blind: bool = False) -> list[str]:
    """Problems with one item, as short messages. Empty means valid. blind=True for the blind
    window (BX- distractors, D6 and D7)."""
    p = []
    if not _id_pattern(item.disruption_id, blind).match(item.id):
        p.append(f"id {item.id} does not fit disruption {item.disruption_id}")
    if not EARLIEST <= item.date <= AS_OF:
        p.append(f"date {item.date} outside {EARLIEST} to {AS_OF}")
    if not re.match(r"^https?://[^\s/]+\.[^\s]+$", item.url):
        p.append(f"url not http(s): {item.url}")
    for field in ("source", "headline", "summary"):
        if not getattr(item, field).strip():
            p.append(f"{field} is empty")
    if word_count(item.summary) > MAX_SUMMARY_WORDS:
        p.append(f"summary has {word_count(item.summary)} words, max {MAX_SUMMARY_WORDS}")

    labels = item.labels
    if labels is None:
        if item.label_status == "verified":
            p.append("verified item has no labels")
        return p
    if labels.disruption_id != item.disruption_id:
        p.append(f"labels.disruption_id {labels.disruption_id} differs from item {item.disruption_id}")
    for field, valid in (("supplier_ids", company.suppliers), ("site_ids", company.sites),
                         ("lane_ids", company.lanes)):
        unknown = [i for i in getattr(labels, field) if i not in valid]
        if unknown:
            p.append(f"unknown {field}: {', '.join(unknown)}")
    commodities = {part.commodity for part in company.parts.values()}
    unknown = [c for c in labels.commodities if c not in commodities]
    if unknown:
        p.append(f"commodities not in parts.csv: {', '.join(unknown)}")
    if labels.is_relevant:
        if labels.event_type is None or labels.severity is None:
            p.append("relevant item needs event_type and severity")
    else:
        if labels.event_type is not None or labels.severity is not None:
            p.append("irrelevant item must have null event_type and severity")
        if labels.entity_ids or labels.commodities:
            p.append("irrelevant item must have no IDs or commodities")
    if item.disruption_id == "distractor" and labels.signal_stage is not SignalStage.NONE:
        p.append("distractor must have signal_stage none")
    if item.disruption_id != "distractor" and labels.is_relevant and labels.signal_stage is SignalStage.NONE:
        p.append("relevant disruption item needs a signal_stage")
    return p


def validate_corpus(items: list[Item], company: Company, blind: bool = False) -> list[str]:
    """All problems in the corpus: per item, plus duplicate IDs, URLs and headlines."""
    problems = [f"{item.id}: {msg}" for item in items for msg in validate_item(item, company, blind)]
    for field in ("id", "url"):
        counts = Counter(getattr(i, field) for i in items)
        problems += [f"duplicate {field}: {v}" for v, n in counts.items() if n > 1]
    counts = Counter((i.date, i.headline.strip().lower()) for i in items)
    problems += [f"duplicate headline on {d}: {h}" for (d, h), n in counts.items() if n > 1]
    return problems


def counts(items: list[Item]) -> dict[str, int]:
    return dict(sorted(Counter(i.disruption_id for i in items).items()))


# Splits (docs/decisions.md section 9)

def make_splits(items: list[Item], lookalike_of: dict[str, str]) -> dict:
    """dev = D1 + D4, test = D2 + D3 + D5. Look-alike distractors follow the disruption they
    mimic (lookalike_of maps distractor ID to D1..D5). The other distractors alternate by ID,
    so both halves span the whole date range: the 1st, 3rd, ... go to dev, the 2nd, 4th, ... to test.
    """
    dev, test = [], []
    rest = []
    for item in sorted(items, key=lambda i: i.id):
        if item.disruption_id in DEV_DISRUPTIONS:
            dev.append(item.id)
        elif item.disruption_id in TEST_DISRUPTIONS:
            test.append(item.id)
        elif item.id in lookalike_of:
            (dev if lookalike_of[item.id] in DEV_DISRUPTIONS else test).append(item.id)
        else:
            rest.append(item.id)
    for n, item_id in enumerate(rest):
        (dev if n % 2 == 0 else test).append(item_id)
    return {"dev": sorted(dev), "test": sorted(test), "lookalike_of": dict(sorted(lookalike_of.items()))}


def load_splits(path: Path = SPLITS_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_splits(splits: dict, items: list[Item]) -> list[str]:
    """Check that splits.json follows the rule in make_splits exactly."""
    ids = {i.id for i in items}
    p = []
    dev, test = set(splits.get("dev", [])), set(splits.get("test", []))
    if dev & test:
        p.append(f"in both splits: {', '.join(sorted(dev & test))}")
    if missing := ids - dev - test:
        p.append(f"in no split: {', '.join(sorted(missing))}")
    if extra := (dev | test) - ids:
        p.append(f"split IDs not in corpus: {', '.join(sorted(extra))}")
    lookalike_of = splits.get("lookalike_of", {})
    for item_id, mimics in lookalike_of.items():
        if mimics not in DISRUPTIONS:
            p.append(f"{item_id}: lookalike_of must be D1 to D5, got {mimics}")
        if not item_id.startswith("DX-"):
            p.append(f"{item_id}: only distractors can be look-alikes")
    if not p and make_splits(items, lookalike_of) != splits:
        p.append("splits.json does not match make_splits(items, lookalike_of)")
    return p


def split_items(items: list[Item], split: str, splits: dict | None = None) -> list[Item]:
    """Items of one split ("dev" or "test")."""
    splits = splits if splits is not None else load_splits()
    if split not in ("dev", "test"):
        raise ValueError(f"Unknown split {split!r}. Valid: dev, test.")
    wanted = set(splits[split])
    return [i for i in items if i.id in wanted]

"""Tests for the corpus models, validator and split rule, and a check of the real files."""
from datetime import date

import pytest
from pydantic import ValidationError

from sdm.corpus import (
    MAX_SUMMARY_WORDS, Item, Labels, load_corpus, make_splits, split_items,
    validate_corpus, validate_item, validate_splits, write_corpus,
)


def labels(**kw) -> Labels:
    base = dict(is_relevant=True, event_type="site_incident", severity=4, supplier_ids=["S01"],
                site_ids=["SS01"], lane_ids=[], commodities=[], disruption_id="D1",
                signal_stage="confirmation")
    return Labels(**(base | kw))


def item(**kw) -> Item:
    base = dict(id="D1-001", date=date(2021, 3, 19), source="Renesas via BusinessWire",
                url="https://www.businesswire.com/news/home/x", headline="Fire at Naka",
                summary="Renesas reports a fire at its Naka fab.", disruption_id="D1",
                labels=labels(), label_status="draft", notes="")
    return Item(**(base | kw))


IRRELEVANT = dict(is_relevant=False, event_type=None, severity=None, supplier_ids=[], site_ids=[],
                  lane_ids=[], commodities=[], disruption_id="distractor", signal_stage="none")


def test_valid_item_has_no_problems(company):
    assert validate_item(item(), company) == []


def test_bad_enum_values_are_rejected():
    with pytest.raises(ValidationError):
        labels(event_type="earthquake")
    with pytest.raises(ValidationError):
        labels(severity=6)
    with pytest.raises(ValidationError):
        labels(signal_stage="late")
    with pytest.raises(ValidationError):
        item(disruption_id="D9")


@pytest.mark.parametrize("changes, expected", [
    ({"id": "D2-001"}, "does not fit disruption"),
    ({"id": "D1-1"}, "does not fit disruption"),
    ({"date": date(2027, 1, 1)}, "outside"),
    ({"url": "www.example.com/x"}, "url not http"),
    ({"headline": " "}, "headline is empty"),
    ({"summary": "word " * (MAX_SUMMARY_WORDS + 1)}, f"max {MAX_SUMMARY_WORDS}"),
    ({"labels": labels(supplier_ids=["S99"])}, "unknown supplier_ids: S99"),
    ({"labels": labels(site_ids=["SS99"])}, "unknown site_ids: SS99"),
    ({"labels": labels(lane_ids=["L9"])}, "unknown lane_ids: L9"),
    ({"labels": labels(commodities=["chips"])}, "commodities not in parts.csv: chips"),
    ({"labels": labels(disruption_id="D2")}, "differs from item"),
    ({"labels": labels(event_type=None)}, "needs event_type and severity"),
    ({"labels": labels(signal_stage="none")}, "needs a signal_stage"),
    ({"labels": None, "label_status": "verified"}, "verified item has no labels"),
])
def test_validate_item_failures(company, changes, expected):
    problems = validate_item(item(**changes), company)
    assert any(expected in p for p in problems), problems


def test_irrelevant_item_rules(company):
    ok = item(id="DX-001", disruption_id="distractor", labels=Labels(**IRRELEVANT))
    assert validate_item(ok, company) == []
    with_ids = item(id="DX-001", disruption_id="distractor",
                    labels=Labels(**(IRRELEVANT | {"supplier_ids": ["S01"]})))
    assert any("no IDs" in p for p in validate_item(with_ids, company))
    with_type = item(id="DX-001", disruption_id="distractor",
                     labels=Labels(**(IRRELEVANT | {"severity": 1})))
    assert any("null event_type" in p for p in validate_item(with_type, company))
    staged = item(id="DX-001", disruption_id="distractor",
                  labels=Labels(**(IRRELEVANT | {"signal_stage": "early"})))
    assert any("signal_stage none" in p for p in validate_item(staged, company))


def test_validate_corpus_finds_duplicates(company):
    a = item()
    b = item(id="D1-002")  # same URL and headline on the same date
    problems = validate_corpus([a, b, item()], company)
    assert any(p.startswith("duplicate id") for p in problems)
    assert any(p.startswith("duplicate url") for p in problems)
    assert any(p.startswith("duplicate headline") for p in problems)


def test_write_and_load_round_trip(tmp_path):
    items = [item(id="D1-002", url="https://a.example/2"), item()]
    path = tmp_path / "items.jsonl"
    write_corpus(items, path)
    loaded = load_corpus(path)
    assert [i.id for i in loaded] == ["D1-001", "D1-002"]
    assert loaded[1] == items[0]


def test_load_corpus_names_the_bad_line(tmp_path):
    path = tmp_path / "items.jsonl"
    path.write_text(item().model_dump_json() + "\n{\"id\": 1}\n")
    with pytest.raises(ValueError, match="line 2"):
        load_corpus(path)


def tiny_corpus() -> list[Item]:
    def it(i, d):
        return item(id=i, disruption_id=d, url=f"https://x.example/{i}", headline=i, labels=None)
    return [it("D1-001", "D1"), it("D2-001", "D2"), it("D3-001", "D3"), it("D4-001", "D4"),
            it("D5-001", "D5"), it("DX-001", "distractor"), it("DX-002", "distractor"),
            it("DX-003", "distractor"), it("DX-004", "distractor"), it("DX-005", "distractor")]


def test_make_splits_rule():
    splits = make_splits(tiny_corpus(), {"DX-002": "D4", "DX-004": "D5"})
    # Look-alikes follow their disruption; the rest (DX-001, DX-003, DX-005) alternate by ID.
    assert splits["dev"] == ["D1-001", "D4-001", "DX-001", "DX-002", "DX-005"]
    assert splits["test"] == ["D2-001", "D3-001", "D5-001", "DX-003", "DX-004"]
    assert validate_splits(splits, tiny_corpus()) == []


def test_validate_splits_failures():
    items = tiny_corpus()
    good = make_splits(items, {"DX-002": "D4"})
    moved = {**good, "dev": good["dev"] + ["D2-001"], "test": [i for i in good["test"] if i != "D2-001"]}
    assert validate_splits(moved, items) == ["splits.json does not match make_splits(items, lookalike_of)"]
    both = {**good, "dev": good["dev"] + ["D2-001"]}
    assert any("in both splits" in p for p in validate_splits(both, items))
    missing = {**good, "test": good["test"][1:]}
    assert any("in no split" in p for p in validate_splits(missing, items))
    bad_mimic = {**good, "lookalike_of": {"DX-002": "D9", "D1-001": "D1"}}
    problems = validate_splits(bad_mimic, items)
    assert any("must be D1 to D5" in p for p in problems)
    assert any("only distractors" in p for p in problems)


def test_split_items():
    items = tiny_corpus()
    splits = make_splits(items, {})
    assert [i.id for i in split_items(items, "test", splits)] == splits["test"]
    with pytest.raises(ValueError, match="Valid: dev, test"):
        split_items(items, "train", splits)

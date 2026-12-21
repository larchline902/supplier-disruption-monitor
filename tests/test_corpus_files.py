"""Checks of the real corpus files in data/corpus/."""
from sdm.corpus import load_corpus, load_splits, split_items, validate_corpus, validate_splits


def test_real_corpus_validates(company):
    items = load_corpus()
    assert validate_corpus(items, company) == []


def test_real_corpus_meets_floors():
    items = load_corpus()
    by = {d: sum(i.disruption_id == d for i in items) for d in ("D1", "D2", "D3", "D4", "D5")}
    assert all(n >= 15 for n in by.values()), by
    assert sum(i.disruption_id == "distractor" for i in items) >= 30
    assert all(i.labels is not None for i in items)
    assert {i.label_status for i in items} <= {"draft", "checked", "verified"}


def test_real_splits_follow_the_rule():
    items = load_corpus()
    splits = load_splits()
    assert validate_splits(splits, items) == []
    dev = {i.disruption_id for i in split_items(items, "dev", splits)}
    assert dev == {"D1", "D4", "distractor"}

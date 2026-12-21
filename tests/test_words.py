"""Completeness of the plain words over every value in the committed data (docs/ux-plan.md section 2)."""
import json
import re

import pytest

from sdm import brief
from sdm import words as W
from sdm.company import default_company
from sdm.paths import DATA_DIR
from sdm.retrieval import load_documents

RUNS = ("dev", "test_final")
CODE = re.compile(r"\b(S\d{2}|SS\d{2}|PT\d{2}|P[1-5]|L[1-5]|CASE-\d+|ALERT-\d+|D[1-5]-\d+|DX-\d+)\b")
BANNED = re.compile(r"\b(fabs?|sites?|alerts?|outages?|triage|exposure)\b", re.IGNORECASE)


def alerts(run):
    return [json.loads(line) for line in (DATA_DIR / "runs" / run / "alerts.jsonl").read_text().splitlines()]


def items(run):
    return [json.loads(line) for line in (DATA_DIR / "runs" / run / "items.jsonl").read_text().splitlines()]


ALL_ALERTS = [a for run in RUNS for a in alerts(run)]
ALL_ITEMS = [i for run in RUNS for i in items(run)]


def test_every_enum_in_both_runs_has_a_word():
    for a in ALL_ALERTS:
        t = a["triage"]
        assert t["severity"] in W.SEVERITY and t["severity"] in W.SEVERITY_COLOUR
        assert t["event_type"] in W.EVENT_TYPES and t["signal_stage"] in W.STAGES
        assert t["confidence"] in W.CONFIDENCE
        for o in (a["note"] or {}).get("options", []):
            assert o["kind"] in W.OPTION_KINDS
    for i in ALL_ITEMS:
        assert (i["event_type"] or "none") in W.EVENT_TYPES
        assert i["signal_stage"] in W.STAGES
        assert i["severity"] is None or i["severity"] in W.SEVERITY


def test_every_flag_in_both_runs_has_a_sentence():
    flags = {f for a in ALL_ALERTS for f in (a["exposure"] or {}).get("flags", [])}
    flags |= {f for i in ALL_ITEMS for f in i["flags"]}
    assert flags
    for f in flags:
        assert any(f.startswith(start) for start in W.FLAGS), f
        assert brief.flag_sentence(f) != "A person should check this one."


def test_every_company_code_has_a_word():
    c = default_company()
    assert set(c.suppliers) == set(W.SUPPLIERS)
    assert set(c.sites) == set(W.SITES)
    assert set(c.parts) == set(W.PARTS) == set(W.PART_STOCK)
    assert set(c.products) == set(W.PRODUCTS) == set(W.PRODUCT_STOCK)
    assert set(c.lanes) == set(W.LANES)
    countries = {s.country_hq for s in c.suppliers.values()} | {s.country for s in c.sites.values()}
    assert countries <= set(W.COUNTRIES)
    assert W.CARRIERS <= set(c.suppliers)


def test_every_document_has_a_plain_name():
    c = default_company()
    for d in load_documents():
        name = brief.doc_name(d.doc_id, c)
        assert name.startswith("Our ") and not CODE.search(name), (d.doc_id, name)
        if d.doc_id.startswith("CT-"):
            assert W.SUPPLIERS[d.doc_id.split("-")[1]] in name
    second = {d.doc_id.split("-")[1] for d in load_documents() if d.title.startswith("Second-source")}
    assert second == W.SECOND_SOURCE_SUPPLIERS


def test_every_corpus_disruption_is_a_story():
    disruptions = {json.loads(line)["disruption_id"] for line in (DATA_DIR / "corpus" / "items.jsonl").read_text().splitlines()}
    assert disruptions - {"distractor"} == set(W.STORIES) == set(W.STORY_ORDER)
    for meta in W.STORIES.values():
        assert meta["run"] in RUNS and meta["anchor_on"] in ("start", "impact")
        assert not CODE.search(meta["title"] + meta["outcome"] + meta["who"])


@pytest.mark.parametrize("table", ["SEVERITY", "EVENT_TYPES", "STAGES", "PARTS", "PRODUCTS", "LANES", "SITES",
                                   "DOCUMENTS", "FLAGS"])
def test_words_are_plain(table):
    for value in getattr(W, table).values():
        assert not CODE.search(value)
        assert not BANNED.search(value), value


def test_glossary_covers_the_terms_the_pages_avoid():
    for term in ("alert", "case", "outage", "triage", "exposure", "fab", "gap", "revenue at risk"):
        assert term in W.GLOSSARY

"""Tests for the automatic citation check in eval/check_citations.py."""
from pathlib import Path

from eval.check_citations import check_alerts, clause_texts, normalise, write_report

FIXTURES = Path(__file__).parent / "fixtures" / "docs"


def alert(options, sources=None, error=None):
    return {"alert_id": "ALERT-0001", "item_id": "D1-001",
            "sources": sources or [{"n": 1, "clause_id": "C-S01-AL-1", "superseded": False},
                                   {"n": 2, "clause_id": "CT-S01-2023:C-S01-FM-2", "superseded": True}],
            "note": {"options": options, "error": error}}


def test_normalise():
    assert normalise("  “Allocates  output”. ") == 'allocates output'


def test_clause_texts_include_superseded_ids():
    texts = clause_texts(FIXTURES)
    assert "C-S01-AL-1" in texts and "CT-S01-2023:C-S01-FM-2" in texts
    assert "seven working days" in texts["CT-S01-2023:C-S01-FM-2"]


def test_valid_and_invalid_citations():
    clauses = clause_texts(FIXTURES)
    options = [
        {"clause_ids": ["C-S01-AL-1"], "invalid_sources": [], "quote": "allocates output in proportion"},
        {"clause_ids": ["C-S01-AL-1"], "invalid_sources": [7], "quote": "made-up words"},
        {"clause_ids": ["C-S01-XX-9"], "invalid_sources": [], "quote": "anything"},
        {"clause_ids": [], "invalid_sources": [], "quote": ""},
        {"clause_ids": ["CT-S01-2023:C-S01-FM-2"], "invalid_sources": [], "quote": "within seven working days"},
    ]
    r = check_alerts([alert(options)], clauses)
    assert r["notes"] == 1 and r["options"] == 5 and r["citations"] == 4
    assert r["citations_resolved"] == 3 and r["invalid_numbers"] == 1
    assert r["quotes_ok"] == 2 and r["options_without_citation"] == 1 and r["options_only_superseded"] == 1
    assert r["notes_all_valid"] == 0


def test_flagged_notes_are_skipped_and_report_is_written(tmp_path):
    clauses = clause_texts(FIXTURES)
    good = alert([{"clause_ids": ["C-S01-AL-1"], "invalid_sources": [], "quote": "fair share"}])
    good["note"]["options"][0]["quote"] = "allocates output in proportion to each customer's firm orders"
    r = check_alerts([good, alert([], error="model API error")], clauses)
    assert r["notes"] == 1 and r["notes_all_valid"] == 1
    path = tmp_path / "citations.md"
    write_report(r, "x.jsonl", path)
    text = path.read_text()
    assert "| Notes with every citation and quote valid | 1 of 1 (100%) |" in text
    assert "ALERT-0001 (D1-001)" in text

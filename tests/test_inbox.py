"""Tests for the inbox data functions (the Streamlit page itself is not tested)."""
import json
from datetime import datetime, timezone

import pytest

from sdm.inbox import (
    Decision, entity_label, exposure_rows, latest_decisions, load_alerts, note_text, quiet_items, record_decision,
    run_key, trace_rows,
)
from sdm.paths import ROOT

RUN = "data/runs/dev"

ALERT = {
    "alert_id": "ALERT-0001", "item_id": "D1-001", "date": "2021-03-19", "case_id": "CASE-001", "cost_usd": 0.01,
    "triage": {"event_type": "site_incident", "severity": 4, "signal_stage": "confirmation",
               "confidence": "high", "rationale": "r"},
    "linked_ids": {"supplier_ids": ["S01"], "site_ids": ["SS01"], "lane_ids": []},
    "exposure": {"report": {
        "affected_parts": [{"part_id": "PT01", "name": "Motor control MCU"}],
        "products": [{"product_id": "P1", "name": "TD-M90", "driving_part_id": "PT01", "cover_days": 75,
                      "gap_days": 15, "revenue_at_risk_chf": 3945205.48}]}, "flags": []},
    "note": {"summary": "Fire at Naka.", "gaps": ["No restart date."], "confidence": "medium", "error": None,
             "options": [{"kind": "allocation", "action": "Ask for allocation [1].", "clause_ids": ["C-S01-AL-1"],
                          "quote": "q"}]},
    "sources": [], "tool_calls": [{"tool_name": "find_supplier", "args": '{"name":"Renesas"}', "result": "Matched."}],
    "model_calls": [{"model": "anthropic:claude-haiku-5-5", "key": "k", "latency_ms": 900,
                     "usage": {"input_tokens": 100, "output_tokens": 20, "requests": 1}}],
}


def test_load_alerts_sorts_and_handles_missing(tmp_path):
    import json
    path = tmp_path / "alerts.jsonl"
    later = {**ALERT, "alert_id": "ALERT-0002", "date": "2021-03-30"}
    path.write_text(json.dumps(later) + "\n" + json.dumps(ALERT) + "\n")
    assert [a["alert_id"] for a in load_alerts(path)] == ["ALERT-0001", "ALERT-0002"]
    assert load_alerts(tmp_path / "none.jsonl") == []


def test_record_and_read_decisions(tmp_path):
    path = tmp_path / "decisions.jsonl"
    now = datetime(2026, 11, 10, 9, 0, tzinfo=timezone.utc)
    record_decision("ALERT-0001", "approve", " Fyodor ", path=path, now=now, run=RUN, item_id="D1-001")
    record_decision("ALERT-0002", "reject", "Ana", "duplicate", path=path, now=now, run=RUN, item_id="D1-002")
    d = record_decision("ALERT-0001", "edit", "Fyodor", edited_note="Shorter note.", path=path, now=now,
                        run=RUN, item_id="D1-001")
    assert d.decided_at == "2026-11-10T09:00:00+00:00" and d.reviewer == "Fyodor" and d.run == RUN
    latest = latest_decisions(RUN, path)
    first = latest[("ALERT-0001", "D1-001")]
    assert first.action == "edit" and first.edited_note == "Shorter note."
    assert latest[("ALERT-0002", "D1-002")].comment == "duplicate"
    assert len(path.read_text().splitlines()) == 3
    assert latest_decisions(RUN, tmp_path / "none.jsonl") == {}


def test_decision_rules(tmp_path):
    path = tmp_path / "d.jsonl"
    key = dict(run=RUN, item_id="D1-001")
    with pytest.raises(ValueError, match="edited note"):
        record_decision("ALERT-0001", "edit", "Fyodor", path=path, **key)
    with pytest.raises(ValueError):
        record_decision("ALERT-0001", "approve", "  ", path=path, **key)
    with pytest.raises(ValueError):
        record_decision("ALERT-0001", "send", "Fyodor", path=path, **key)
    with pytest.raises(TypeError):
        record_decision("ALERT-0001", "approve", "Fyodor", path=path)  # run and item are required
    assert record_decision("ALERT-0001", "approve", "F", edited_note="ignored", path=path, **key).edited_note is None


def test_table_note_and_trace():
    assert entity_label(ALERT) == "S01, SS01"
    assert exposure_rows(ALERT) == [{"part": "PT01 Motor control MCU", "product": "P1 TD-M90", "cover days": 75,
                                     "days short": 15, "CHF at risk": 3945205}]
    assert exposure_rows({**ALERT, "exposure": None}) == []
    text = note_text(ALERT)
    assert text.startswith("Fire at Naka.") and "1. (allocation) Ask for allocation [1]. [C-S01-AL-1]" in text
    assert "Gaps: No restart date." in text and note_text({**ALERT, "note": None}) == ""
    rows = trace_rows(ALERT)
    assert rows[0] == {"kind": "model", "name": "anthropic:claude-haiku-5-5", "detail": "100 in, 20 out, 900 ms"}
    assert rows[1]["kind"] == "tool" and rows[1]["name"] == "find_supplier"


def test_quiet_items_lists_items_without_an_alert(tmp_path):
    (tmp_path / "alerts.jsonl").write_text("")
    rows = [{"item_id": "DX-001", "date": "2021-03-20", "alert": False, "is_relevant": False, "severity": None,
             "linked_ids": []},
            {"item_id": "D1-001", "date": "2021-03-19", "alert": True, "is_relevant": True, "severity": 4,
             "linked_ids": ["S01"]},
            {"item_id": "D1-002", "date": "2021-03-18", "alert": False, "is_relevant": True, "severity": 2,
             "linked_ids": ["S01", "SS01"]}]
    (tmp_path / "items.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    quiet = quiet_items(tmp_path / "alerts.jsonl", {"DX-001": "Renault launches a car"})
    assert [q["item"] for q in quiet] == ["D1-002", "DX-001"]
    assert quiet[1]["headline"] == "Renault launches a car" and quiet[1]["linked"] == "none"
    assert quiet[0]["linked"] == "S01, SS01" and quiet[0]["headline"] == ""
    assert quiet_items(tmp_path / "missing" / "alerts.jsonl") == []


def test_a_decision_in_one_run_does_not_mark_another_run(tmp_path):
    # Alert IDs restart at ALERT-0001 in every run; decisions used to be keyed by alert ID only,
    # so approving dev ALERT-0001 showed test_final ALERT-0001 as approved too.
    path = tmp_path / "decisions.jsonl"
    dev = run_key(ROOT / "data" / "runs" / "dev" / "alerts.jsonl")
    test = run_key(ROOT / "data" / "runs" / "test_final" / "alerts.jsonl")
    assert (dev, test) == ("data/runs/dev", "data/runs/test_final")
    record_decision("ALERT-0001", "approve", "Anna", path=path, run=dev, item_id="D1-001")
    assert ("ALERT-0001", "D1-001") in latest_decisions(dev, path)
    assert latest_decisions(test, path) == {}
    # Same run folder, but the alert ID now points to another item (the run was redone).
    assert ("ALERT-0001", "D1-003") not in latest_decisions(dev, path)


def test_old_decisions_without_a_run_apply_to_no_run(tmp_path):
    path = tmp_path / "decisions.jsonl"
    old = '{"alert_id": "ALERT-0001", "action": "approve", "reviewer": "Anna", "comment": "", ' \
          '"edited_note": null, "decided_at": "2026-11-01T09:00:00+00:00"}'
    path.write_text(old + "\n")
    assert Decision.model_validate_json(old).run is None
    assert latest_decisions("data/runs/dev", path) == {}


def test_run_key_outside_the_repository_is_the_absolute_folder(tmp_path):
    assert run_key(tmp_path / "alerts.jsonl") == tmp_path.resolve().as_posix()

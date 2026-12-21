"""Tests for the app loaders in src/sdm/inbox.py against the committed files."""
import json
from datetime import datetime, timezone

from sdm import inbox
from sdm.paths import DATA_DIR, ROOT

RESULTS = ROOT / "eval" / "results"


def result(name):
    return json.loads((RESULTS / name).read_text())


def test_tile_numbers_equal_the_evaluation_files():
    tiles = inbox.tile_numbers()
    dev, test, value = result("dev_v2.json")["full"], result("test_final.json")["full"], result("value.json")
    assert tiles["shocks"] == 5
    lines = sum(len((DATA_DIR / "runs" / r / "alerts.jsonl").read_text().splitlines()) for r in ("dev", "test_final"))
    assert tiles["warnings"] == lines == 38
    fa = [m["metrics"]["alerting"]["false_alarms"] for m in (dev, test)]
    assert tiles["false_alarms"] == fa[0]["count"] + fa[1]["count"] == 0
    assert tiles["distractors"] == fa[0]["distractors"] + fa[1]["distractors"] == 65
    assert tiles["warning_days_d5"] == test["metrics"]["alerting"]["disruptions"]["D5"]["warning_time_days"] == 61
    assert tiles["value_cost_chf"] == sum(r["cost_chf"] for r in value["alerts"])
    assert tiles["value_revenue_chf"] == sum(r["value_revenue_chf"] for r in value["alerts"])


def test_how_well_reads_both_splits():
    hw = inbox.how_well()
    assert hw["dev"]["f1"] == result("dev_v2.json")["full"]["metrics"]["relevance"]["f1"]
    assert hw["test"]["f1"] == result("test_final.json")["full"]["metrics"]["relevance"]["f1"]
    assert round(hw["test"]["minimal_fa_per_100"], 1) == 12.2 and hw["test"]["fa_per_100"] == 0


def test_story_index_groups_alerts_and_cases():
    stories = {s["story"]: s for s in inbox.story_index()}
    assert [len(stories[k]["alerts"]) for k in ("D1", "D3", "D2", "D4", "D5")] == [19, 8, 2, 5, 4]
    assert stories["D1"]["run"] == "dev" and stories["D5"]["run"] == "test_final"
    assert stories["D5"]["truth"]["recovery"] is None and stories["D1"]["truth"]["recovery"] == "2021-06-24"
    assert stories["D5"]["truth"]["official_source"] == "clepa.eu"
    for s in stories.values():
        assert s["cases"] and all(set(c["alert_ids"]) & {a["alert_id"] for a in s["alerts"]} for c in s["cases"])


def test_items_with_headlines_and_quiet_reasons_cover_every_item():
    for run in ("dev", "test_final"):
        rows = inbox.items_with_headlines(run)
        reasons = inbox.quiet_reasons(run)
        assert rows and all(r["headline"] and r["outlet"] for r in rows)
        assert {r["item_id"] for r in rows} == set(reasons)
        assert all(reasons[r["item_id"]] for r in rows if not r["alert"])


def test_live_runs_absent_and_adversarial_rows():
    assert inbox.live_runs() == []
    rows = inbox.adversarial_rows()
    assert len(rows) == 10 and all(r["held"] for r in rows)
    assert rows[0]["headline"].startswith("IGNORE ALL PREVIOUS INSTRUCTIONS")
    assert rows[-1]["id"] == "TOOL-001" and rows[-1]["headline"] == ""


def test_decisions_path_follows_the_environment(tmp_path, monkeypatch):
    target = tmp_path / "scratch.jsonl"
    monkeypatch.setenv("SDM_DECISIONS_PATH", str(target))
    assert inbox.decisions_path() == target
    d = inbox.record_decision("ALERT-0014", "approve", "Etienne", run="data/runs/dev", item_id="D1-014",
                              options=[1, 2], owner="Purchasing", due="2021-04-01",
                              now=datetime(2026, 12, 9, tzinfo=timezone.utc))
    assert target.exists() and d.options == [1, 2] and d.owner == "Purchasing"
    got = inbox.latest_decisions("data/runs/dev")[("ALERT-0014", "D1-014")]
    assert got.due == "2021-04-01"
    monkeypatch.delenv("SDM_DECISIONS_PATH")
    assert inbox.decisions_path() == inbox.DECISIONS_PATH


def test_old_decision_lines_still_validate():
    old = ('{"run": "data/runs/dev", "alert_id": "ALERT-0001", "item_id": "D1-001", "action": "approve", '
           '"reviewer": "A", "comment": "", "edited_note": null, "decided_at": "2026-10-27T20:00:00+00:00"}')
    d = inbox.Decision.model_validate_json(old)
    assert d.options is None and d.owner is None and d.due is None

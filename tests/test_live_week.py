"""The live week report (eval/run_live_week.py): expected against actual, with no model call."""
import json
from pathlib import Path

from eval import run_live_week as lw

PLAN = json.loads(lw.PLAN.read_text(encoding="utf-8"))


def _got(relevant=True, severity=2, alert=False, error=None):
    return {"is_relevant": relevant, "event_type": "trade_policy" if relevant else None,
            "severity": severity if relevant else None, "alert": alert, "linked": ["S05"] if relevant else [],
            "error": error, "alert_cost_usd": 0.0}


def test_the_plan_is_real_news_with_an_expectation_each():
    assert len(PLAN["items"]) == 7
    for item in PLAN["items"]:
        assert item["url"].startswith("https://") and item["date"].startswith("2026-11-")
        assert len(item["summary"].split()) <= 80
        assert set(item["expect"]) == {"is_relevant", "event_type", "severity", "alert", "why"}
        assert not item["expect"]["alert"] or item["expect"]["severity"] >= 3      # a warning needs severity 3
    assert sum(not i["expect"]["is_relevant"] for i in PLAN["items"]) == 2          # two look-alikes


def test_verdict_names_the_first_difference():
    expect = {"is_relevant": True, "severity": 3, "alert": True}
    assert lw.verdict(expect, None) == "not run"
    assert lw.verdict(expect, _got(error="model API error")) == "flagged"
    assert lw.verdict(expect, _got(relevant=False)) == "relevance differs"
    assert lw.verdict(expect, _got(severity=2, alert=False)) == "warning differs"
    assert lw.verdict(expect, _got(severity=3, alert=True)) == "as expected"
    assert lw.verdict({"is_relevant": True, "severity": 1, "alert": False}, _got(severity=3, alert=False)) == "severity differs"
    assert lw.verdict({"is_relevant": False, "severity": None, "alert": False}, _got(relevant=False)) == "as expected"


def test_summary_counts_warnings_and_false_alarms():
    rows = [{"expect": i["expect"], "got": _got(relevant=i["expect"]["is_relevant"], alert=i["expect"]["alert"],
                                                severity=i["expect"]["severity"] or 2)} for i in PLAN["items"]]
    rows[-1]["got"] = _got(relevant=True, severity=3, alert=True)                   # a false alarm on a look-alike
    for r in rows:
        r["verdict"] = lw.verdict(r["expect"], r["got"])
    s = lw.summarise(rows)
    assert (s["items"], s["ran"], s["lookalikes"], s["false_alarms"]) == (7, 7, 2, 1)
    assert s["warnings"] == 2 and s["warnings_expected"] == 1 and s["as_expected"] == 6
    assert s["relevant_found"] == s["relevant"] == 5


def test_report_renders_before_anything_has_run():
    rows = [{**{k: i[k] for k in ("date", "source", "url", "headline")}, "id": None, "expect": i["expect"], "got": None,
             "verdict": "not run"} for i in PLAN["items"]]
    text = lw.render(PLAN, rows, lw.summarise(rows))
    assert "0 of 7 items run" in text and text.count("not run") >= 7 and "—" not in text

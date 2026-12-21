"""Unit tests for eval/metrics.py on tiny hand-made inputs."""
import json
from datetime import date

import pytest

from eval.metrics import Row, Window, alerting, cost, evaluate, linking, load_windows, prf, relevance
from eval.metrics import event_type_accuracy, severity_scores
from eval.run_triage_eval import write_table
from sdm.cache import Usage
from sdm.corpus import Labels
from sdm.triage import Triage, TriageLinks

HAIKU = "anthropic:claude-haiku-5-5"


def gold(relevant=True, et="site_incident", sev=4, s=(), si=(), la=(), d="D1", stage="confirmation"):
    if not relevant:
        return Labels(is_relevant=False, disruption_id=d, signal_stage="none" if d == "distractor" else stage)
    return Labels(is_relevant=True, event_type=et, severity=sev, supplier_ids=list(s), site_ids=list(si),
                  lane_ids=list(la), disruption_id=d, signal_stage=stage)


def pred(relevant=True, et="site_incident", sev=4):
    return Triage(is_relevant=relevant, event_type=et if relevant else None, severity=sev if relevant else None,
                  companies=[], locations=[], commodities=[], signal_stage="confirmation" if relevant else "none",
                  confidence="high", rationale="r")


def row(i, d, g, p, links=TriageLinks(), usage=None):
    return Row(item_id=i, date=d, gold=g, triage=p, links=links, usage_by_model=usage or {}, latency_ms=100)


WINDOWS = {
    "D1": Window("D1", date(2021, 3, 19), date(2021, 3, 19), date(2021, 6, 24)),
    "D4": Window("D4", date(2023, 11, 19), date(2023, 12, 15), date(2026, 10, 27)),
}


def test_prf():
    assert prf(2, 1, 1) == {"precision": 2 / 3, "recall": 2 / 3, "f1": pytest.approx(2 / 3),
                            "tp": 2, "fp": 1, "fn": 1}
    assert prf(0, 0, 0)["f1"] is None
    assert prf(0, 1, 1)["f1"] == 0.0


def test_relevance_event_type_severity():
    rows = [
        row("a", date(2021, 3, 19), gold(sev=4), pred(sev=4)),                 # TP, type ok, exact
        row("b", date(2021, 3, 20), gold(sev=4), pred(et="other", sev=2)),     # TP, type wrong, off by 2
        row("c", date(2021, 3, 21), gold(sev=3), pred(relevant=False)),        # FN
        row("d", date(2021, 3, 22), gold(relevant=False, d="distractor"), pred(sev=1)),  # FP
        row("e", date(2021, 3, 23), gold(relevant=False, d="distractor"), pred(relevant=False)),  # TN
    ]
    r = relevance(rows)
    assert (r["tp"], r["fp"], r["fn"]) == (2, 1, 1)
    assert event_type_accuracy(rows) == {"accuracy": 1 / 3, "n": 3}
    s = severity_scores(rows)
    assert s["exact"] == 1 / 3 and s["within_one"] == 1 / 3


def test_linking_counts_pairs_and_ignores_ids_when_not_relevant():
    rows = [
        row("a", date(2021, 3, 19), gold(s=["S01"], si=["SS01"]), pred(),
            TriageLinks(supplier_ids=["S01", "S02"], site_ids=["SS01"])),
        row("b", date(2021, 3, 20), gold(s=["S01"]), pred(relevant=False), TriageLinks(supplier_ids=["S01"])),
    ]
    m = linking(rows)
    assert (m["supplier"]["tp"], m["supplier"]["fp"], m["supplier"]["fn"]) == (1, 1, 1)
    assert (m["site"]["tp"], m["site"]["fp"], m["site"]["fn"]) == (1, 0, 0)
    assert m["lane"]["f1"] is None
    assert (m["all"]["tp"], m["all"]["fp"], m["all"]["fn"]) == (2, 1, 1)


def test_time_to_alert_warning_time_and_false_alarms():
    l1 = TriageLinks(lane_ids=["L1", "L2"])
    s01 = TriageLinks(supplier_ids=["S01"], site_ids=["SS01"])
    rows = [
        # D1: first item not alerted (severity 2), alert two days later on the right entity.
        row("D1-001", date(2021, 3, 19), gold(s=["S01"], si=["SS01"]), pred(sev=2), s01),
        row("D1-002", date(2021, 3, 21), gold(s=["S01"], si=["SS01"]), pred(sev=4), s01),
        # D4: early alert on a wrong entity does not count; right entity on 2023-12-01.
        row("D4-001", date(2023, 11, 20), gold(et="logistics", sev=2, la=["L1", "L2"], d="D4", stage="early"),
            pred(et="logistics", sev=3), TriageLinks(supplier_ids=["S05"])),
        row("D4-002", date(2023, 12, 1), gold(et="logistics", sev=3, la=["L1", "L2"], d="D4"),
            pred(et="logistics", sev=3), l1),
        # Distractors: one false alarm inside the D4 window, one quiet.
        row("DX-001", date(2024, 1, 5), gold(relevant=False, d="distractor"), pred(et="logistics", sev=3), l1),
        row("DX-002", date(2020, 1, 5), gold(relevant=False, d="distractor"), pred(relevant=False)),
    ]
    a = alerting(rows, WINDOWS)
    d1, d4 = a["disruptions"]["D1"], a["disruptions"]["D4"]
    assert d1["time_to_alert_days"] == 2 and d1["first_alert"] == "D1-002"
    assert d1["first_signal_ok"] is False
    assert d1["alerts"] == 1
    assert d4["warning_time_days"] == 14 and d4["first_alert"] == "D4-002"
    assert d4["alerts"] == 2
    fa = a["false_alarms"]
    assert fa["count"] == 1 and fa["per_100_distractors"] == 50.0
    assert fa["per_window"] == {"D1": 0, "D4": 1} and fa["items"] == ["DX-001"]


def test_no_alert_gives_missing_times():
    rows = [row("D1-001", date(2021, 3, 19), gold(s=["S01"]), pred(relevant=False))]
    d1 = alerting(rows, WINDOWS)["disruptions"]["D1"]
    assert d1["time_to_alert_days"] is None and d1["first_alert"] is None
    assert alerting(rows, WINDOWS)["false_alarms"]["per_100_distractors"] is None


def test_cost_by_model():
    u = {HAIKU: Usage(input_tokens=1_000_000, output_tokens=200_000, requests=10)}
    rows = [row("a", date(2021, 3, 19), gold(), pred(), usage=u), row("b", date(2021, 3, 20), gold(), pred())]
    c = cost(rows)
    assert c["by_model"][HAIKU]["usd"] == pytest.approx(0.10 + 0.10)
    assert c["usd_per_item"] == pytest.approx(0.10)
    assert c["tokens_per_item"] == 600_000
    assert c["latency_ms_per_item"] == 100


def test_flagged_items_are_listed():
    flagged = pred(relevant=False).model_copy(update={"error": "model API error"})
    rows = [row("a", date(2021, 3, 19), gold(), flagged)]
    assert evaluate(rows, WINDOWS)["flagged"] == ["a"]


def test_load_windows_reads_ground_truth():
    w = load_windows()
    assert w["D1"].event_start == date(2021, 3, 19) and w["D1"].end == date(2021, 6, 24)
    assert w["D4"].official_impact == date(2023, 12, 15) and w["D4"].end == date(2026, 10, 27)


def test_write_table(tmp_path):
    rows = [row("D1-001", date(2021, 3, 19), gold(s=["S01"]), pred(), TriageLinks(supplier_ids=["S01"]),
                usage={HAIKU: Usage(input_tokens=1000, output_tokens=100, requests=1)})]
    for prompt in ("minimal", "full"):
        result = {"prompt": prompt, "model": HAIKU, "date": "2026-10-27", "n_items": 1,
                  "metrics": evaluate(rows, WINDOWS)}
        (tmp_path / f"triage_{prompt}_claude-haiku-5-5_2026-10-27.json").write_text(json.dumps(result))
    text = write_table(tmp_path).read_text()
    assert "| full | claude-haiku-5-5 | 2026-10-27 | 1 | 1.00 |" in text
    assert "| minimal |" in text
    assert text.count("\n| ") == 3  # header, minimal, full
    assert "None" not in text and "| n/a |" in text  # no D4 items, so no warning time

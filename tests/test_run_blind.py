"""Tests for the blind-window runner (eval/run_blind.py), with mocked models only."""
import json
import sys
from datetime import date

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm import triage as triage_module
from sdm.cache import ModelCache
from sdm.corpus import Item, Labels
from sdm.paths import ROOT

sys.path.insert(0, str(ROOT))

from eval import run_blind  # noqa: E402
from eval.metrics import Row  # noqa: E402
from sdm.triage import Triage, TriageLinks  # noqa: E402


def item(i: str, d: date, headline: str, labels: dict | None, status: str = "checked") -> Item:
    disruption = "distractor" if i.startswith("BX") else i[:2]
    return Item(id=i, date=d, source="Wire", url=f"https://x.example/{i}", headline=headline, summary=headline + ".",
                disruption_id=disruption, labels=Labels(disruption_id=disruption, **labels) if labels else None,
                label_status=status)


PORT = dict(is_relevant=True, event_type="logistics", severity=2, lane_ids=["L1"], signal_stage="confirmation")
STRIKE = dict(is_relevant=True, event_type="labour", severity=3, supplier_ids=["S21"], lane_ids=["L1", "L2"],
              signal_stage="confirmation")
NOT = dict(is_relevant=False, signal_stage="none")
ITEMS = [item("D6-001", date(2025, 7, 29), "Typhoon shuts Ningbo port", PORT),
         item("D7-001", date(2025, 10, 8), "Maersk says Rotterdam strike halts terminals", STRIKE),
         item("BX-001", date(2025, 10, 4), "China bars Nexperia exports", NOT)]
TRIAGE = {
    "Typhoon": dict(is_relevant=True, event_type="logistics", severity=2, signal_stage="confirmation",
                    companies=[], locations=["Ningbo"]),
    "Rotterdam": dict(is_relevant=True, event_type="labour", severity=3, signal_stage="confirmation",
                      companies=["Maersk"], locations=["Rotterdam"]),
    "Nexperia": dict(is_relevant=True, event_type="trade_policy", severity=3, signal_stage="early",
                     companies=["Nexperia", "NXP"], locations=["China"]),
}


def triage_model(messages, info: AgentInfo) -> ModelResponse:
    text = " ".join(str(p.content) for m in messages for p in m.parts if p.part_kind == "user-prompt")
    fields = next(v for k, v in TRIAGE.items() if k in text)
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(commodities=[], confidence="high",
                                                                           rationale="r", **fields))])


def test_gold_alert_and_expected_alerts_follow_the_alert_rule():
    assert [run_blind.gold_alert(i) for i in ITEMS] == [False, True, False]
    assert run_blind.expected_alerts(ITEMS) == {"D6": [], "D7": ["D7-001"], "distractor": []}
    assert not run_blind.gold_alert(item("D6-002", date(2025, 8, 1), "x", PORT | {"severity": 3, "lane_ids": []}))


def test_load_blind_refuses_draft_or_missing_labels(tmp_path):
    path = tmp_path / "blind.jsonl"
    path.write_text("\n".join(i.model_dump_json() for i in [ITEMS[0], item("D6-002", date(2025, 8, 1), "x", None,
                                                                             "draft")]) + "\n")
    with pytest.raises(ValueError, match="no checked labels"):
        run_blind.load_blind(path)
    path.write_text(ITEMS[0].model_dump_json() + "\n")
    assert [i.id for i in run_blind.load_blind(path)] == ["D6-001"]


def test_misses_name_every_field_that_differs():
    by_id = {i.id: i for i in ITEMS}
    rows = [Row(item_id="D6-001", date=ITEMS[0].date, gold=ITEMS[0].labels,
                triage=Triage(is_relevant=True, event_type="logistics", severity=2, signal_stage="confirmation",
                              companies=[], locations=[], commodities=[], confidence="high", rationale="r"),
                links=TriageLinks()),
            Row(item_id="BX-001", date=ITEMS[2].date, gold=ITEMS[2].labels,
                triage=Triage(is_relevant=True, event_type="trade_policy", severity=3, signal_stage="early",
                              companies=["NXP"], locations=[], commodities=[], confidence="high", rationale="r"),
                links=TriageLinks(supplier_ids=["S02"]))]
    out = run_blind.misses(rows, by_id)
    assert [(m["item_id"], m["why"]) for m in out] == [("D6-001", ["linking"]), ("BX-001", ["relevance", "alert"])]
    assert out[0]["gold"] == "logistics sev 2, L1" and out[0]["predicted"] == "logistics sev 2, none"
    assert out[1]["gold"] == "not relevant" and out[1]["predicted"] == "trade_policy sev 3, S02"


def test_spend_guard_stops_above_the_limit():
    from sdm.cache import Usage
    from sdm.replay import ModelCallSummary, ReplayRecord

    guard = run_blind.spend_guard(0.001, "test")
    call = ModelCallSummary(model="anthropic:claude-sonnet-5-5", key="k", usage=Usage(input_tokens=400, output_tokens=0),
                            latency_ms=1)
    record = ReplayRecord(item_id="D6-001", date="2025-07-29", output={}, model_calls=[call], tool_calls=[],
                          usage=call.usage, latency_ms=1)
    guard(record)  # USD 0.0008
    with pytest.raises(run_blind.SpendLimit, match="D6-001"):
        guard(record)


def test_thread_line_says_no_alert_expected_or_the_time_to_alert():
    m = {"alerting": {"disruptions": {"D6": {"items": 3, "alerts": 0, "first_alert": None, "first_alert_date": None},
                                      "D7": {"items": 2, "alerts": 1, "first_alert": "D7-001",
                                             "first_alert_date": "2025-10-08", "time_to_alert_days": 0}}}}
    assert run_blind.thread_line("D6", m, []).endswith("no alert expected, none raised.")
    assert "time to alert 0 days (first alert D7-001)" in run_blind.thread_line("D7", m, ["D7-001"])
    m["alerting"]["disruptions"]["D6"].update(alerts=1, first_alert="D6-001", first_alert_date="2025-07-29")
    assert run_blind.thread_line("D6", m, []).endswith("no alert expected, first alert D6-001 on 2025-07-29.")


@pytest.fixture
def blind_env(tmp_path, monkeypatch):
    """The runner pointed at a three-item blind file and temporary run, cache and result folders."""
    blind = tmp_path / "blind.jsonl"
    blind.write_text("\n".join(i.model_dump_json() for i in ITEMS) + "\n")
    (tmp_path / "look.json").write_text(json.dumps({"BX-001": "D3"}))
    (tmp_path / "blind.csv").write_text(
        "disruption_id,name,event_start_date,first_public_signal_date,official_impact_date,official_impact_source_url,"
        "recovery_or_end_date,regions,commodities,named_suppliers,named_downstream_companies,notes\n"
        "D6,Typhoons,2025-07-28,2025-07-28,2025-08-08,https://x.example,2025-08-11,CN,,,,\n"
        "D7,Strike,2025-10-08,2025-10-07,2025-10-09,https://x.example,2025-10-31,NL,,,,\n")
    (tmp_path / "results").mkdir()
    monkeypatch.setattr(run_blind, "BLIND_PATH", blind)
    monkeypatch.setattr(run_blind, "LOOKALIKES_PATH", tmp_path / "look.json")
    monkeypatch.setattr(run_blind, "BLIND_CSV", tmp_path / "blind.csv")
    monkeypatch.setattr(run_blind, "CACHE_PATH", tmp_path / "cache.jsonl")
    monkeypatch.setattr(run_blind, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run_blind, "prereg_commit", lambda: "abc1234")
    monkeypatch.setattr(run_blind, "EMBEDDERS", {
        "hash": {"out": {"minimal": tmp_path / "min", "full": tmp_path / "full"}, "variant": "", "results": "blind"}})

    class Maker:
        def retrieve(self, it, t, links):
            return []

        def write_note(self, it, t, links, a, s):
            return None

    monkeypatch.setattr(run_blind.NoteMaker, "from_docs", classmethod(lambda cls, **kw: Maker()))
    with triage_module.agent.override(model=FunctionModel(triage_model)):
        yield tmp_path


def test_record_run_scores_reports_and_then_refuses_a_second_record(blind_env, monkeypatch):
    # No exposure model in the test: the full column skips the stock check.
    real = run_blind.PipelineConfig

    def config(**kw):
        return real(**({"assess_exposure": False} | kw))

    monkeypatch.setattr(run_blind, "PipelineConfig", config)
    assert run_blind.main(["--cache", "record"]) == 0
    report = (blind_env / "results" / "blind.md").read_text()
    data = json.loads((blind_env / "results" / "blind.json").read_text())
    assert "pre-registered in commit `abc1234`" in report and report.index("What was expected") < report.index(
        "What happened")
    assert data["meta"]["expected_alerts"] == {"D6": [], "D7": ["D7-001"], "distractor": []}
    full = data["full"]["metrics"]["alerting"]
    assert full["false_alarms"]["items"] == ["BX-001"] and full["disruptions"]["D7"]["alerts"] == 1
    assert "BX-001 (mimics D3)" in report and "| D6-001 |" in report  # the Ningbo item linked no lane
    assert data["meta"]["api_calls"] == 6
    # A second record run is refused; replay is allowed and makes no API call.
    assert run_blind.main(["--cache", "record"]) == 1
    assert run_blind.main(["--cache", "replay"]) == 0
    assert json.loads((blind_env / "results" / "blind.json").read_text())["meta"]["api_calls"] == 0
    assert ModelCache(blind_env / "cache.jsonl", "replay").entries


def test_the_committed_blind_file_validates_against_the_company_data(company):
    from sdm.corpus import BLIND_PATH, load_corpus, validate_corpus

    if not BLIND_PATH.exists():
        pytest.skip("blind.jsonl is not collected yet")
    items = load_corpus(BLIND_PATH)
    assert validate_corpus(items, company, blind=True) == []
    assert {i.disruption_id for i in items} == {"D6", "D7", "distractor"}
    assert all(i.label_status == "checked" for i in items)
    lookalikes = json.loads(run_blind.LOOKALIKES_PATH.read_text())
    assert set(lookalikes) == {i.id for i in items if i.disruption_id == "distractor"}
    assert set(lookalikes.values()) <= {"D1", "D2", "D3", "D4", "D5", "D6", "D7"}

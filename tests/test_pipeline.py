"""Tests for the case store and the pipeline, with mocked models only."""
import json
from datetime import date

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, ToolCallPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm import agent as exposure_agent
from sdm import triage as triage_module
from sdm.cache import CacheMiss, ModelCache
from sdm.cases import CaseStore
from sdm.corpus import Item
from sdm.pipeline import PipelineConfig, run_pipeline
from sdm.replay import TestSplitGuard

D = date(2021, 3, 19)


# Case store

def test_first_alert_opens_and_later_alert_updates():
    store = CaseStore()
    case, action = store.on_alert("A1", "I1", D, {"S01", "SS01"}, 4, "confirmation")
    assert action == "opened" and case.case_id == "CASE-001" and case.entity_ids == ["S01", "SS01"]
    same, action = store.on_alert("A2", "I2", date(2021, 3, 30), {"SS01"}, 5, "impact")
    assert action == "updated" and same is case
    assert case.alert_ids == ["A1", "A2"] and case.severity == 5 and case.peak_severity == 5
    assert case.stage == "impact" and case.updated == date(2021, 3, 30)


def test_other_entity_opens_a_second_case_and_entities_merge():
    store = CaseStore()
    store.on_alert("A1", "I1", D, {"L1", "L2"}, 3, "confirmation")
    other, action = store.on_alert("A2", "I2", D, {"S05"}, 3, "early")
    assert action == "opened" and other.case_id == "CASE-002"
    merged, _ = store.on_alert("A3", "I3", D, {"L2", "S21"}, 3, "confirmation")
    assert merged.case_id == "CASE-001" and merged.entity_ids == ["L1", "L2", "S21"]


def test_recovery_closes_matching_cases_only():
    store = CaseStore()
    store.on_alert("A1", "I1", D, {"S01"}, 4, "confirmation")
    store.on_alert("A2", "I2", D, {"L1"}, 3, "confirmation")
    closed = store.on_recovery("I3", date(2021, 6, 25), {"S01", "SS01"})
    assert [c.case_id for c in closed] == ["CASE-001"]
    assert closed[0].status == "closed" and closed[0].closed == date(2021, 6, 25)
    assert store.cases[1].status == "open"
    # A new alert after closing opens a fresh case.
    case, action = store.on_alert("A3", "I4", date(2021, 7, 1), {"S01"}, 3, "early")
    assert action == "opened" and case.case_id == "CASE-003"
    assert store.on_recovery("I5", D, {"S99"}) == []


def test_alert_without_entities_is_refused():
    with pytest.raises(ValueError, match="linked entity"):
        CaseStore().on_alert("A1", "I1", D, set(), 3, "early")


def test_alert_on_two_open_cases_merges_them_into_the_oldest():
    # Used to update only the oldest case and copy the other case's entities into it, leaving
    # the younger case open, so later alerts on its entities split across two cases.
    store = CaseStore()
    store.on_alert("A1", "I1", date(2021, 2, 17), {"S02"}, 4, "confirmation")
    store.on_alert("A2", "I2", date(2021, 3, 19), {"S01"}, 5, "confirmation")
    case, action = store.on_alert("A3", "I3", date(2021, 3, 20), {"S01", "S02"}, 4, "impact")
    first, second = store.cases
    assert case is first and action == "updated"
    assert first.entity_ids == ["S01", "S02"] and first.alert_ids == ["A1", "A2", "A3"]
    assert first.merged_case_ids == ["CASE-002"] and first.peak_severity == 5 and first.status == "open"
    assert second.status == "merged" and second.merged_into == "CASE-001"
    assert [e.action for e in first.history] == ["opened", "merged", "updated"]
    later, _ = store.on_alert("A4", "I4", date(2021, 3, 22), {"S01"}, 5, "impact")
    assert later is first and store.open_cases_for({"S01", "S02"}) == [first]
    # A new case after a merge still gets the next free number.
    assert store.on_alert("A5", "I5", D, {"L1"}, 3, "early")[0].case_id == "CASE-003"


def test_recovery_on_some_entities_keeps_the_case_open():
    # Used to close the whole case when one of its entities recovered (test run, D5-008 on S06).
    store = CaseStore()
    store.on_alert("A1", "I1", D, {"S05", "S06", "S07"}, 4, "confirmation")
    assert store.on_recovery("I2", date(2021, 4, 1), {"S06"}) == []
    case = store.cases[0]
    assert case.status == "open" and case.partly_recovered
    assert case.entity_ids == ["S05", "S07"] and case.recovered_entity_ids == ["S06"]
    assert case.history[-1].action == "partly_recovered" and case.history[-1].entity_ids == ["S06"]
    assert store.on_alert("A2", "I3", date(2021, 4, 2), {"S07"}, 3, "impact")[0] is case
    closed = store.on_recovery("I4", date(2021, 5, 1), {"S05", "S07"})
    assert closed == [case] and case.status == "closed" and case.closed == date(2021, 5, 1)


def test_cases_json_has_no_new_fields_without_merges_or_partial_recoveries():
    store = CaseStore()
    store.on_alert("A1", "I1", D, {"S01"}, 4, "confirmation")
    store.on_recovery("I2", D, {"S01"})
    case = json.loads(store.model_dump_json())["cases"][0]
    assert not {"merged_into", "merged_case_ids", "recovered_entity_ids"} & set(case)
    assert all(set(e) == {"date", "item_id", "action", "severity", "stage"} for e in case["history"])
    assert CaseStore.model_validate_json(store.model_dump_json()) == store


# Pipeline

def item(i: str, d: date, headline: str) -> Item:
    return Item(id=i, date=d, source="Wire", url=f"https://x.example/{i}", headline=headline,
                summary=headline + ".", disruption_id="distractor" if i.startswith("DX") else i[:2])


ITEMS = [
    item("D1-001", date(2021, 3, 19), "Fire halts Renesas Naka fab"),
    item("DX-001", date(2021, 3, 20), "Renault launches a new car"),
    item("D1-002", date(2021, 3, 30), "Renesas says Naka restart takes 100 days"),
    item("D1-003", date(2021, 6, 25), "Renesas Naka back to full production"),
]

TRIAGE = {
    "Fire halts": dict(is_relevant=True, event_type="site_incident", severity=4, signal_stage="confirmation"),
    "Renault": dict(is_relevant=False, event_type=None, severity=None, signal_stage="none"),
    "restart takes": dict(is_relevant=True, event_type="site_incident", severity=5, signal_stage="impact"),
    "full production": dict(is_relevant=True, event_type="site_incident", severity=1, signal_stage="recovery"),
    "restart lags": dict(is_relevant=True, event_type="site_incident", severity=3, signal_stage="recovery"),
}


def user_text(messages: list[ModelMessage]) -> str:
    return " ".join(p.content for m in messages if isinstance(m, ModelRequest)
                    for p in m.parts if isinstance(p, UserPromptPart))


class Models:
    def __init__(self):
        self.calls = 0

    def triage(self, messages, info: AgentInfo) -> ModelResponse:
        self.calls += 1
        text = user_text(messages)
        fields = next(v for k, v in TRIAGE.items() if k in text)
        relevant = fields["is_relevant"]
        out = dict(companies=["Renesas"] if relevant else ["Renault"],
                   locations=["Naka", "Hitachinaka"] if relevant else [], commodities=[],
                   confidence="high", rationale="r", **fields)
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, out)])

    def exposure(self, messages, info: AgentInfo) -> ModelResponse:
        self.calls += 1
        if not any(p.part_kind == "tool-return" for m in messages for p in m.parts):
            return ModelResponse(parts=[ToolCallPart("find_supplier", {"name": "Renesas"})])
        out = dict(supplier_ids=[], site_ids=["SS01"], lane_ids=[], outage_days=90,
                   rationale="Naka fire, 90 days.", confidence="high")
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, out)])


@pytest.fixture
def models():
    m = Models()
    with triage_module.agent.override(model=FunctionModel(m.triage)), \
            exposure_agent.agent.override(model=FunctionModel(m.exposure)):
        yield m


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_pipeline_writes_alerts_items_and_cases(tmp_path, models):
    sources = [{"n": 1, "clause_id": "C-S01-AL-1"}]
    config = PipelineConfig(retrieve=lambda it, t, links: sources,
                            write_note=lambda it, t, links, a, s: {"summary": f"note for {it.id}", "sources": len(s)})
    alerts, cases = run_pipeline(ITEMS, ModelCache(tmp_path / "c.jsonl", "record"), config, tmp_path / "run",
                                 splits={"test": []})
    assert [a["item_id"] for a in alerts] == ["D1-001", "D1-002"]
    first = alerts[0]
    assert set(first) == {"alert_id", "item_id", "date", "triage", "linked_ids", "exposure", "case_id", "note",
                          "sources", "tool_calls", "model_calls", "cost_usd"}
    assert first["alert_id"] == "ALERT-0001" and first["case_id"] == "CASE-001"
    assert first["linked_ids"] == {"supplier_ids": ["S01"], "site_ids": ["SS01"], "lane_ids": []}
    assert round(first["exposure"]["report"]["total_revenue_at_risk_chf"]) == 6_246_575
    assert first["note"] == {"summary": "note for D1-001", "sources": 1} and first["sources"] == sources
    assert [t["tool_name"] for t in first["tool_calls"]] == ["find_supplier"]
    assert len(first["model_calls"]) == 2 and first["cost_usd"] > 0

    items = read_jsonl(tmp_path / "run" / "items.jsonl")
    assert [i["item_id"] for i in items] == ["D1-001", "DX-001", "D1-002", "D1-003"]
    assert items[1]["alert"] is False and items[1]["model_calls"] == 1
    assert items[2]["case_action"] == "updated"
    assert items[3]["closed_cases"] == ["CASE-001"] and items[3]["alert"] is False

    saved = json.loads((tmp_path / "run" / "cases.json").read_text())
    assert len(saved["cases"]) == 1 and saved["cases"][0]["status"] == "closed"
    assert [e["action"] for e in saved["cases"][0]["history"]] == ["opened", "updated", "closed"]
    assert cases.cases[0].peak_severity == 5


def test_second_run_replays_without_calls_and_writes_identical_files(tmp_path, models):
    path = tmp_path / "c.jsonl"
    run_pipeline(ITEMS, ModelCache(path, "record"), PipelineConfig(), tmp_path / "a", splits={"test": []})
    calls = models.calls
    cache = ModelCache(path, "replay")
    run_pipeline(ITEMS, cache, PipelineConfig(), tmp_path / "b", splits={"test": []})
    assert models.calls == calls and cache.api_calls == 0
    for name in ("alerts.jsonl", "items.jsonl", "cases.json"):
        assert (tmp_path / "a" / name).read_text() == (tmp_path / "b" / name).read_text(), name


def test_exposure_can_be_switched_off(tmp_path, models):
    alerts, _ = run_pipeline(ITEMS, ModelCache(None, "off"), PipelineConfig(assess_exposure=False),
                             tmp_path / "run", splits={"test": []})
    assert alerts[0]["exposure"] is None and alerts[0]["note"] is None and alerts[0]["sources"] == []


def test_pipeline_keeps_the_test_split_guard(tmp_path, models):
    with pytest.raises(TestSplitGuard):
        run_pipeline(ITEMS, ModelCache(None, "off"), PipelineConfig(), tmp_path / "run",
                     splits={"test": ["D1-001"]})


def test_recovery_item_that_meets_the_alert_definition_alerts_then_closes(tmp_path, models):
    items = [ITEMS[0], item("D1-004", date(2021, 4, 17), "Renesas restart lags at 10 percent")]
    alerts, cases = run_pipeline(items, ModelCache(None, "off"), PipelineConfig(assess_exposure=False),
                                 tmp_path / "run", splits={"test": []})
    assert [a["item_id"] for a in alerts] == ["D1-001", "D1-004"]
    assert alerts[1]["case_id"] == "CASE-001"
    assert cases.cases[0].status == "closed"
    assert [e.action for e in cases.cases[0].history] == ["opened", "updated", "closed"]


def test_exposure_agent_factory_gets_the_item_text(tmp_path, models):
    # PipelineConfig.exposure_agent swaps the exposure agent, e.g. for the one over MCP (--mcp).
    seen = []

    def factory(text):
        seen.append(text)
        return exposure_agent.agent

    alerts, _ = run_pipeline(ITEMS, ModelCache(None, "off"), PipelineConfig(exposure_agent=factory),
                             tmp_path / "run", splits={"test": []})
    assert len(seen) == len(alerts) == 2 and "Fire halts Renesas Naka fab" in seen[0]
    assert alerts[0]["exposure"]["request"]["site_ids"] == ["SS01"]


def test_exposure_over_mcp_never_replays_the_in_process_output(tmp_path, models):
    # --mcp used to share cache keys with the in-process agent, so the MCP agent never ran.
    path = tmp_path / "c.jsonl"
    run_pipeline(ITEMS[:1], ModelCache(path, "record"), PipelineConfig(), tmp_path / "a", splits={"test": []})

    def mcp_model(messages, info: AgentInfo) -> ModelResponse:
        out = dict(supplier_ids=["S01"], site_ids=[], lane_ids=[], outage_days=10, rationale="r",
                   confidence="high")
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, out)])

    mcp_like = Agent(FunctionModel(mcp_model), output_type=exposure_agent.ExposureRequest, defer_model_check=True)
    config = PipelineConfig(exposure_agent=lambda text: mcp_like, exposure_variant="mcp")
    alerts, _ = run_pipeline(ITEMS[:1], ModelCache(path, "record"), config, tmp_path / "b", splits={"test": []})
    assert alerts[0]["exposure"]["request"]["outage_days"] == 10
    with pytest.raises(CacheMiss):
        run_pipeline(ITEMS[:1], ModelCache(tmp_path / "other.jsonl", "replay"), config, tmp_path / "c",
                     splits={"test": []})


def test_pipeline_main_sets_the_mcp_variant(tmp_path, monkeypatch):
    import sdm.pipeline as pipeline

    seen = []
    monkeypatch.setattr(pipeline, "run_pipeline", lambda items, cache, config, out: (seen.append(config), ([], CaseStore()))[1])
    assert pipeline.main(["--mcp", "--out", str(tmp_path)]) == 0
    assert pipeline.main(["--out", str(tmp_path)]) == 0
    assert seen[0].exposure_variant == "mcp" and seen[0].exposure_agent is not None
    assert seen[1].exposure_variant == "" and seen[1].exposure_agent is None


def test_items_log_carries_exposure_flags_and_note_errors(tmp_path):
    # The per-item log used to show triage errors only.
    def triage_ok(messages, info):
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
            is_relevant=True, event_type="site_incident", severity=4, companies=["Renesas"], locations=["Naka"],
            commodities=[], signal_stage="confirmation", confidence="high", rationale="r"))])

    def overloaded(messages, info):
        raise ModelHTTPError(529, "anthropic:x", "overloaded")

    config = PipelineConfig(write_note=lambda it, t, links, a, s: {"summary": "No note drafted", "error": "budget"})
    with triage_module.agent.override(model=FunctionModel(triage_ok)), \
            exposure_agent.agent.override(model=FunctionModel(overloaded)):
        alerts, _ = run_pipeline(ITEMS[:1], ModelCache(None, "off"), config, tmp_path / "run", splits={"test": []})
    flags = read_jsonl(tmp_path / "run" / "items.jsonl")[0]["flags"]
    assert alerts[0]["exposure"]["flags"][0].startswith("Model API error")
    assert flags == [f"exposure: {alerts[0]['exposure']['flags'][0]}", "note: budget"]

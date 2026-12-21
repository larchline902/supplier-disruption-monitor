"""Tests for the agentic follow-up (plan 5b), with mocked models."""
from datetime import date

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm import followup
from sdm import triage as triage_module
from sdm.cache import CacheMiss, ModelCache, use_cache
from sdm.corpus import Item
from sdm.followup import History, apply, follow_up, needs_followup
from sdm.pipeline import PipelineConfig, run_pipeline
from sdm.triage import Triage, TriageLinks


def item(i, d, h):
    return Item(id=i, date=d, source="Wire", url=f"https://x.example/{i}", headline=h, summary=h + ".",
                disruption_id="D4" if i.startswith("D4") else "distractor")


def tri(**kw) -> Triage:
    base = dict(is_relevant=True, event_type="logistics", severity=2, companies=["Maersk"], locations=["Red Sea"],
                commodities=[], signal_stage="early", confidence="low", rationale="unsure")
    return Triage(**(base | kw))


def test_history_only_returns_earlier_items_in_the_window():
    h = History()
    h.add(item("D4-001", date(2023, 11, 19), "Ship seized"), {"L1", "L2"})
    h.add(item("D4-002", date(2023, 12, 1), "Attack near Bab al-Mandab"), {"L1"})
    h.add(item("D4-003", date(2023, 12, 20), "Later news"), {"L1"})
    h.today, h.current_id = date(2023, 12, 3), "D4-009"
    text = h.related("L1", days_back=7)
    assert "Attack near Bab al-Mandab" in text and "Ship seized" not in text and "Later news" not in text
    assert "Ship seized" in h.related("L1", days_back=30)
    assert h.related("S99").startswith("No earlier items")
    assert "Later news" not in h.related("L1", days_back=9999)  # capped at 30 days, never the future


def test_needs_followup():
    assert needs_followup(tri(), TriageLinks())
    assert needs_followup(tri(confidence="high"), TriageLinks(notes=["ambiguous company 'Samsung': S10"]))
    assert not needs_followup(tri(confidence="high"), TriageLinks())
    assert not needs_followup(tri(error="api"), TriageLinks())


def test_wide_trigger_adds_medium_confidence_next_to_the_threshold():
    assert not needs_followup(tri(confidence="medium", severity=2), TriageLinks())
    assert needs_followup(tri(confidence="medium", severity=2), TriageLinks(), "wide")
    assert needs_followup(tri(confidence="medium", severity=3), TriageLinks(), "wide")
    assert not needs_followup(tri(confidence="medium", severity=4), TriageLinks(), "wide")
    assert not needs_followup(tri(confidence="high", severity=3), TriageLinks(), "wide")
    assert not needs_followup(tri(confidence="medium", severity=3, error="api"), TriageLinks(), "wide")


def test_follow_up_calls_the_tool_and_revises():
    h = History()
    h.add(item("D4-001", date(2023, 12, 14), "Maersk Gibraltar attacked"), {"L1", "L2"})

    def model(messages, info: AgentInfo) -> ModelResponse:
        returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
        if not returns:
            return ModelResponse(parts=[ToolCallPart("related_items", {"entity_id": "L1", "days_back": 7})])
        assert "Maersk Gibraltar attacked" in returns[0].content
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
            is_relevant=True, severity=3, confidence="medium", rationale="Attacks are ongoing."))])

    with followup.agent.override(model=FunctionModel(model)):
        rev = follow_up(h, item("D4-002", date(2023, 12, 15), "Maersk pauses Red Sea"), tri(),
                        TriageLinks(lane_ids=["L1", "L2"]))
    revised = apply(tri(), rev)
    assert revised.severity == 3 and revised.confidence == "medium"
    assert "Follow-up: Attacks are ongoing." in revised.rationale


def test_budget_trip_keeps_first_triage():
    def loop(messages, info):
        return ModelResponse(parts=[ToolCallPart("related_items", {"entity_id": "L1"})])
    with followup.agent.override(model=FunctionModel(loop)):
        rev = follow_up(History(), item("D4-002", date(2023, 12, 15), "x"), tri(), TriageLinks(lane_ids=["L1"]))
    assert rev.error and apply(tri(), rev) == tri()


def test_not_relevant_revision_clears_type_and_severity():
    from sdm.followup import Revision
    out = apply(tri(), Revision(is_relevant=False, severity=None, confidence="high", rationale="Different firm."))
    assert out.is_relevant is False and out.event_type is None and out.severity is None


def test_pipeline_with_followup_raises_an_alert(tmp_path):
    items = [item("D4-001", date(2023, 12, 14), "Maersk Gibraltar attacked in the Red Sea"),
             item("D4-002", date(2023, 12, 15), "Maersk pauses Red Sea transits")]

    def triage_model(messages, info):
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, tri().model_dump(mode="json", exclude={"error"}))])

    def follow_model(messages, info):
        if not any(isinstance(p, ToolReturnPart) for m in messages for p in m.parts):
            return ModelResponse(parts=[ToolCallPart("related_items", {"entity_id": "L1"})])
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
            is_relevant=True, severity=3, confidence="medium", rationale="Ongoing."))])

    with triage_module.agent.override(model=FunctionModel(triage_model)), \
            followup.agent.override(model=FunctionModel(follow_model)):
        without, _ = run_pipeline(items, ModelCache(None, "off"), PipelineConfig(assess_exposure=False),
                                  tmp_path / "a", splits={"test": []})
        with_f, _ = run_pipeline(items, ModelCache(None, "off"), PipelineConfig(assess_exposure=False, followup=True),
                                 tmp_path / "b", splits={"test": []})
    assert without == []
    assert [a["item_id"] for a in with_f] == ["D4-001", "D4-002"]
    assert any(t["tool_name"] == "related_items" for t in with_f[1]["tool_calls"])


def answer_from_history(messages, info: AgentInfo) -> ModelResponse:
    """Calls related_items once, then rates severity 4 if it found earlier items, else 2."""
    returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
    if not returns:
        return ModelResponse(parts=[ToolCallPart("related_items", {"entity_id": "L1"})])
    found = not str(returns[-1].content).startswith("No earlier items")
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
        is_relevant=True, severity=4 if found else 2, confidence="high", rationale="r"))])


EARLIER = item("D4-001", date(2023, 12, 14), "Maersk Gibraltar attacked")
CURRENT = item("D4-002", date(2023, 12, 15), "Maersk pauses Red Sea")


def with_earlier() -> History:
    h = History()
    h.add(EARLIER, {"L1"})
    return h


def test_followup_answer_is_not_replayed_for_a_different_history(tmp_path):
    # The cache key used to ignore what related_items returned, so an answer given with earlier
    # items replayed for a run where the tool returns nothing.
    cache = ModelCache(tmp_path / "c.jsonl", "record")
    with followup.agent.override(model=FunctionModel(answer_from_history)), use_cache(cache):
        first = follow_up(with_earlier(), CURRENT, tri(), TriageLinks(lane_ids=["L1"]))
        second = follow_up(History(), CURRENT, tri(), TriageLinks(lane_ids=["L1"]))
        again = follow_up(with_earlier(), CURRENT, tri(), TriageLinks(lane_ids=["L1"]))
    assert (first.severity, second.severity, again.severity) == (4, 2, 4)
    assert cache.api_calls == 2 and cache.hits == 1


def test_entry_recorded_before_the_history_key_replays_only_if_still_valid(tmp_path):
    # Entries in the committed caches were stored under the key without the history; they replay
    # when every related_items result they recorded is what the tool returns now.
    path = tmp_path / "c.jsonl"
    old = ModelCache(path, "record")
    h = with_earlier()
    h.today, h.current_id = CURRENT.date, CURRENT.id
    token = followup._history.set(h)
    try:
        with followup.agent.override(model=FunctionModel(answer_from_history)):
            old.run(followup.agent, followup.build_input(CURRENT, tri(), TriageLinks(lane_ids=["L1"])),
                    model=followup.MODEL, instructions=followup.INSTRUCTIONS, output_type=followup.Revision)
    finally:
        followup._history.reset(token)
    replay_cache = ModelCache(path, "replay")
    with use_cache(replay_cache):
        assert follow_up(with_earlier(), CURRENT, tri(), TriageLinks(lane_ids=["L1"])).severity == 4
        assert replay_cache.hits == 1
        with pytest.raises(CacheMiss):
            follow_up(History(), CURRENT, tri(), TriageLinks(lane_ids=["L1"]))


def test_fingerprint_covers_what_related_items_can_see():
    def fp(h: History) -> str:
        h.today, h.current_id = CURRENT.date, CURRENT.id
        return h.fingerprint()

    base = fp(with_earlier())
    assert base == fp(with_earlier()) and base != fp(History())
    old = with_earlier()
    old.add(item("D4-000", date(2023, 10, 1), "Too old to show"), {"L1"})
    unlinked = with_earlier()
    unlinked.add(item("DX-001", date(2023, 12, 14), "Not linked"), set())
    assert fp(old) == base and fp(unlinked) == base
    near = with_earlier()
    near.add(item("D4-003", date(2023, 12, 1), "Within 30 days"), {"S21"})
    assert fp(near) != base


def test_same_related_results_handles_bad_recorded_arguments():
    from sdm.cache import CallRecord, ToolCall, Usage

    h = with_earlier()
    h.today, h.current_id = CURRENT.date, CURRENT.id
    record = CallRecord(key="k", model="m", input_preview="", output={}, usage=Usage(), latency_ms=0,
                        tool_calls=[ToolCall(tool_name="related_items", args="not json", result="x")])
    assert followup.same_related_results(h, record) is False
    record.tool_calls = [ToolCall(tool_name="related_items", args='{"entity_id": "L1"}', result=None),
                         ToolCall(tool_name="other", args="{}", result="y")]
    assert followup.same_related_results(h, record) is True

"""Tests for the sdm command line (run-item), with mocked models."""
import json

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.test import TestModel

from sdm import agent as exposure_agent
from sdm import cli
from sdm import mitigation
from sdm import triage as triage_module
from sdm.cli import load_live, main, make_live_item

ARGS = ["run-item", "--url", "https://x.example/mofcom", "--headline", "MOFCOM extends rare earth suspension",
        "--date", "2026-11-10", "--summary", "China's commerce ministry extends the suspension of the October "
        "2025 rare earth export controls by one year."]


@pytest.fixture
def dirs(tmp_path):
    return ["--live-path", str(tmp_path / "live.jsonl"), "--cache-dir", str(tmp_path / "cache"),
            "--runs-dir", str(tmp_path / "runs")]


@pytest.fixture
def models():
    with triage_module.agent.override(model=TestModel()), exposure_agent.agent.override(model=TestModel()), \
            mitigation.agent.override(model=TestModel()):
        yield


def test_run_item_adds_and_runs(tmp_path, dirs, models, capsys):
    assert main(ARGS + dirs) == 0
    live = load_live(tmp_path / "live.jsonl")
    assert [i.id for i in live] == ["LV-001"] and live[0].disruption_id == "live" and live[0].labels is None
    out = capsys.readouterr().out
    assert "LV-001 added and run" in out
    items = (tmp_path / "runs" / "live" / "LV-001" / "items.jsonl").read_text().splitlines()
    assert json.loads(items[0])["item_id"] == "LV-001"
    assert (tmp_path / "cache" / "live.jsonl").exists()


def test_second_item_gets_next_id_and_duplicate_url_is_refused(tmp_path, dirs, models, capsys):
    main(ARGS + dirs)
    other = ARGS.copy()
    other[2] = "https://x.example/other"
    assert main(other + dirs) == 0
    assert [i.id for i in load_live(tmp_path / "live.jsonl")] == ["LV-001", "LV-002"]
    assert main(ARGS + dirs) == 2
    assert "already a live item" in capsys.readouterr().out


@pytest.mark.parametrize("change, message", [
    ({"day": "10 Nov 2026"}, "YYYY-MM-DD"),
    ({"summary": "word " * 81}, "at most 80"),
    ({"url": "not a url"}, "url not http"),
    ({"headline": " "}, "headline is empty"),
])
def test_bad_input_is_refused_with_a_reason(change, message):
    args = dict(url="https://x.example/a", headline="H", day="2026-11-10", summary="S", source="Me") | change
    result = make_live_item(existing=[], **args)
    assert isinstance(result, str) and message in result


def test_replay_mode_without_cache_fails_loudly(tmp_path, dirs):
    from sdm.cache import CacheMiss

    with pytest.raises(CacheMiss):
        main(ARGS + dirs + ["--cache", "replay"])


def test_run_item_drafts_notes_unless_switched_off(tmp_path, dirs, monkeypatch):
    seen = []
    monkeypatch.setattr(cli, "run_pipeline",
                        lambda items, cache, config, out, **kwargs: (seen.append(config), ([], None))[1])
    assert main(ARGS + dirs) == 0
    assert seen[0].retrieve is not None and seen[0].write_note is not None
    other = ["--url", "https://x.example/other"]
    assert main(ARGS[:1] + other + ARGS[3:] + dirs + ["--no-notes"]) == 0
    assert seen[1].retrieve is None and seen[1].write_note is None


def test_run_item_refuses_a_url_from_the_corpus():
    # A test-split item pasted into run-item used to bypass the test-split guard.
    from sdm.corpus import load_corpus, split_items

    d5 = next(i for i in split_items(load_corpus(), "test") if i.id == "D5-001")
    result = make_live_item(d5.url, d5.headline, d5.date.isoformat(), d5.summary, d5.source, [])
    assert isinstance(result, str) and "already corpus item D5-001" in result
    other = make_live_item("https://x.example/new", "H", "2026-11-10", "S", "Me", [], corpus=[d5])
    assert not isinstance(other, str) and other.id == "LV-001"


def alerting_triage_model(messages, info):
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
        is_relevant=True, event_type="site_incident", severity=4, companies=["Renesas"], locations=["Naka"],
        commodities=[], signal_stage="confirmation", confidence="high", rationale="r"))])


def test_live_alerts_and_cases_keep_counting_across_calls(tmp_path, dirs, capsys):
    # Every run-item call used to start a fresh case store, so each live alert was ALERT-0001, CASE-001.
    with triage_module.agent.override(model=FunctionModel(alerting_triage_model)), \
            exposure_agent.agent.override(model=TestModel()):
        assert main(ARGS + dirs + ["--no-notes", "--cache", "off"]) == 0
        other = ["--url", "https://x.example/naka-2", "--headline", "Renesas Naka still down"]
        assert main(ARGS[:1] + other + ARGS[5:] + dirs + ["--no-notes", "--cache", "off"]) == 0
    out = capsys.readouterr().out
    assert "ALERT-0001" in out and "ALERT-0002" in out
    live = tmp_path / "runs" / "live"
    second = json.loads((live / "LV-002" / "alerts.jsonl").read_text())
    assert second["alert_id"] == "ALERT-0002" and second["case_id"] == "CASE-001"
    state = json.loads((live / "state.json").read_text())
    assert state["n_alerts"] == 2 and len(state["cases"]["cases"]) == 1
    assert state["cases"]["cases"][0]["alert_ids"] == ["ALERT-0001", "ALERT-0002"]


def test_failed_run_adds_nothing_so_a_retry_works(tmp_path, dirs, models):
    # A failed run used to leave its item in the live corpus, so the retry was refused as a duplicate.
    from sdm.cache import CacheMiss

    with pytest.raises(CacheMiss):
        main(ARGS + dirs + ["--cache", "replay"])
    assert load_live(tmp_path / "live.jsonl") == [] and not (tmp_path / "runs" / "live" / "state.json").exists()
    assert main(ARGS + dirs) == 0
    assert [i.id for i in load_live(tmp_path / "live.jsonl")] == ["LV-001"]


@pytest.mark.parametrize("provider, model", [
    ("gemini", "google:gemini-3.5-flash-lite"),
    ("openai", "openai:gpt-5.4-mini"),
])
def test_live_provider_routes_all_model_calls(tmp_path, dirs, models, monkeypatch, provider, model):
    monkeypatch.setenv("SDM_PROVIDER", provider)
    calls = []
    run_sync = Agent.run_sync

    def record_model(agent, *args, **kwargs):
        calls.append(kwargs["model"])
        return run_sync(agent, *args, **kwargs)

    monkeypatch.setattr(Agent, "run_sync", record_model)
    with triage_module.agent.override(model=FunctionModel(alerting_triage_model)):
        assert main(ARGS + dirs) == 0
    assert calls == [model] * 3
    alerts = tmp_path / "runs" / "live" / "LV-001" / "alerts.jsonl"
    alert = json.loads(alerts.read_text(encoding="utf-8"))
    assert [call["model"] for call in alert["model_calls"]] == calls
    assert alert["cost_usd"] > 0


def test_provider_failure_leaves_the_article_retryable(tmp_path, dirs, models, capsys):
    def fail(messages, info):
        raise ModelAPIError("mock-model", "Simulated provider outage")

    with triage_module.agent.override(model=FunctionModel(fail)):
        assert main(ARGS + dirs) == 1
    assert "First read failed" in capsys.readouterr().out
    assert not (tmp_path / "live.jsonl").exists()
    assert not (tmp_path / "runs" / "live").exists()
    assert main(ARGS + dirs) == 0

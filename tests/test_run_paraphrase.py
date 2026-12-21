"""Tests for the paraphrase runner (eval/run_paraphrase.py), with mocked models only."""
import json
import sys
from datetime import date

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm import paraphrase as P
from sdm import triage as triage_module
from sdm.corpus import Item, Labels
from sdm.paths import ROOT

sys.path.insert(0, str(ROOT))

from eval import run_paraphrase as R  # noqa: E402
from eval.metrics import Row  # noqa: E402
from sdm.triage import Triage, TriageLinks  # noqa: E402

FIRE = Labels(is_relevant=True, event_type="site_incident", severity=4, supplier_ids=["S01"], site_ids=["SS01"],
              disruption_id="D1", signal_stage="confirmation")
NOT = Labels(is_relevant=False, disruption_id="distractor", signal_stage="none")
ITEMS = [Item(id="D1-001", date=date(2021, 3, 19), source="Wire", url="https://x.example/1",
              headline="Fire halts Renesas Naka fab", summary="A fire stopped the Renesas plant in Naka, Japan.",
              disruption_id="D1", labels=FIRE, label_status="checked"),
         Item(id="DX-001", date=date(2021, 3, 20), source="Wire", url="https://x.example/2",
              headline="Renault launches a car", summary="Renault showed a new car in Paris.",
              disruption_id="distractor", labels=NOT, label_status="checked")]
SPLITS = {"dev": ["D1-001", "DX-001"], "test": [], "lookalike_of": {"DX-001": "D1"}}


def rewriter(messages, info: AgentInfo) -> ModelResponse:
    """A faithful rewrite: the same words in another order (style b is set in the test below)."""
    text = " ".join(str(p.content) for m in messages for p in m.parts if p.part_kind == "user-prompt")
    head = text.split("Headline: ")[1].split("\n")[0]
    summary = text.split("Summary: ")[1].split("\n")[0]
    out = ({"headline": "Renesas fab in Naka halted by fire", "summary": "In Naka, Japan, a fire stopped the Renesas plant."}
           if "Renesas" in head else {"headline": head, "summary": summary})
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, out)])


def triager(messages, info: AgentInfo) -> ModelResponse:
    text = " ".join(str(p.content) for m in messages for p in m.parts if p.part_kind == "user-prompt")
    if "fire" in text.lower():
        fields = dict(is_relevant=True, event_type="site_incident", severity=4, signal_stage="confirmation",
                      companies=["Renesas"], locations=["Naka"])
    else:  # the blaze rewrite and the Renault item
        fields = dict(is_relevant=False, event_type=None, severity=None, signal_stage="none", companies=[],
                      locations=[])
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(commodities=[], confidence="high",
                                                                           rationale="r", **fields))])


def row(item_id: str, alert: bool) -> Row:
    t = Triage(is_relevant=alert, event_type="site_incident" if alert else None, severity=4 if alert else None,
               signal_stage="confirmation" if alert else "none", companies=[], locations=[], commodities=[],
               confidence="high", rationale="r")
    return Row(item_id=item_id, date=date(2021, 3, 19), gold=FIRE if item_id.startswith("D1") else NOT, triage=t,
               links=TriageLinks(supplier_ids=["S01"] if alert else []))


def test_agreement_and_lookalike_rate_compare_with_the_original_run():
    rows = [row("D1-001.a", True), row("D1-001.b", False), row("DX-001.a", True)]
    a = R.agreement(rows, {"D1-001": True, "DX-001": False})
    assert a["items"] == 3 and a["same"] == 1 and round(a["share"], 2) == 0.33
    assert a["flips"] == [{"id": "D1-001.b", "original_alert": True, "rewrite_alert": False},
                          {"id": "DX-001.a", "original_alert": False, "rewrite_alert": True}]
    look = R.lookalike_rate(rows, {"DX-001": "D1"})
    assert look == {"lookalikes": 1, "false_alarms": 1, "items": ["DX-001.a"], "per_100": 100.0}
    assert R.agreement([], {})["share"] is None and R.lookalike_rate([], {})["per_100"] is None


def test_spend_guard_counts_each_call_once_and_stops():
    spend = R.Spend(0.001)
    spend.add("anthropic:claude-sonnet-5-5", 100, 0, "x")
    with pytest.raises(R.SpendLimit, match="at y"):
        spend.add("anthropic:claude-sonnet-5-5", 500, 0, "y")  # USD 0.0012 in all


@pytest.fixture
def env(tmp_path, monkeypatch):
    for name, alerts in (("dev", {"D1-001": True, "DX-001": False}), ("dev_minimal", {"D1-001": True, "DX-001": False})):
        (tmp_path / name).mkdir()
        (tmp_path / name / "results.jsonl").write_text(
            "".join(json.dumps({"result": {"item_id": i, "alert": a}}) + "\n" for i, a in alerts.items()))
    (tmp_path / "dev_v2.json").write_text(json.dumps({p: {"metrics": {"alerting": {"disruptions": {
        "D1": {"time_to_alert_days": 0, "first_alert": "D1-001"}}}}} for p in ("full", "minimal")}))
    monkeypatch.setattr(R, "load_corpus", lambda: ITEMS)
    monkeypatch.setattr(R, "load_splits", lambda: SPLITS)
    monkeypatch.setattr(R, "ORIGINAL_RUNS", {("full", "dev"): tmp_path / "dev", ("minimal", "dev"): tmp_path / "dev_minimal",
                                             ("full", "test"): tmp_path / "dev", ("minimal", "test"): tmp_path / "dev_minimal"})
    monkeypatch.setattr(R, "RECORDED", {"dev": tmp_path / "dev_v2.json"})
    monkeypatch.setattr(R, "OUT", tmp_path / "runs")
    monkeypatch.setattr(R, "REPORT", tmp_path / "paraphrase.md")
    monkeypatch.setattr(R, "RESULTS_JSON", tmp_path / "paraphrase.json")
    monkeypatch.setattr(R, "ITEMS_OUT", tmp_path / "paraphrase.jsonl")
    monkeypatch.setattr(R, "CACHE_PATH", tmp_path / "cache.jsonl")
    with P.agent.override(model=FunctionModel(rewriter)), triage_module.agent.override(model=FunctionModel(triager)):
        yield tmp_path


def test_record_run_writes_rewrites_scores_flips_and_then_refuses(env, monkeypatch):
    # Style b of the fire item hides the fire behind 'blaze', which the mock triage does not read as a fire.
    real = P.rewrite_item

    def by_style(item, style, cache, company=None):
        out = real(item, style, cache, company)
        if style == "b" and out.rewrite and "Renesas" in item.headline:
            out.rewrite = P.Rewrite(headline="Blaze at Japanese chip plant",
                                    summary="A plant in Naka, Japan, was stopped by a blaze, Renesas said.")
        return out

    monkeypatch.setattr(R.paraphrase, "rewrite_item", by_style)
    assert R.main(["--cache", "record"]) == 0
    kept = [json.loads(line)["id"] for line in (env / "paraphrase.jsonl").read_text().splitlines()]
    assert kept == ["D1-001.a", "D1-001.b", "DX-001.a", "DX-001.b"]
    data = json.loads((env / "paraphrase.json").read_text())
    cell = data["cells"]["full b dev"]
    assert cell["agreement"]["flips"] == [{"id": "D1-001.b", "original_alert": True, "rewrite_alert": False}]
    assert data["cells"]["full a dev"]["agreement"]["share"] == 1.0
    assert data["timing"]["full orig"]["D1"]["days"] == 0 and data["timing"]["full b"]["D1"]["days"] is None
    report = (env / "paraphrase.md").read_text()
    assert "| D1-001.b | full | alert | no alert |" in report and "Rewrites kept: 4 of 4" in report
    assert data["api_calls"] > 0
    assert R.main(["--cache", "record"]) == 1
    assert R.main(["--cache", "replay"]) == 0
    assert json.loads((env / "paraphrase.json").read_text())["api_calls"] == 0

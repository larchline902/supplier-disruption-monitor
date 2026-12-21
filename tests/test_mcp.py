"""MCP server and client, offline: the server runs as a subprocess over stdio, the model is mocked."""
import asyncio
import sys
from pathlib import Path

from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm import agent as exposure
from sdm.cache import ModelCache, use_cache
from sdm.mcp_server import build_server

EVENT = "Date: 2021-03-19\nHeadline: Fire stops the Renesas Naka factory\nA fire stopped the N3 line for about 90 days."


def scripted(messages, info: AgentInfo) -> ModelResponse:
    returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
    if not returns:
        return ModelResponse(parts=[ToolCallPart("find_supplier", {"name": "Renesas"}),
                                    ToolCallPart("find_sites", {"place": "Naka"})])
    if len(returns) == 2:
        return ModelResponse(parts=[ToolCallPart("get_exposure", {"site_ids": ["SS01"], "outage_days": 90})])
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
        supplier_ids=[], site_ids=["SS01"], lane_ids=[], outage_days=90, rationale="r", confidence="high"))])


def test_server_lists_the_four_tools():
    server = build_server()
    names = sorted(t.name for t in asyncio.run(server.list_tools()))
    assert names == ["find_sites", "find_supplier", "get_exposure", "list_lanes"]


def test_assess_in_process_and_over_mcp_give_identical_results():
    off = ModelCache(None, "off")
    with exposure.agent.override(model=FunctionModel(scripted)), use_cache(off):
        local = exposure.assess(EVENT)
    remote_agent = exposure.mcp_agent()
    with remote_agent.override(model=FunctionModel(scripted)), use_cache(off):
        remote = exposure.assess(EVENT, exposure_agent=remote_agent)
    assert [t.tool_name for t in remote.tool_calls] == ["find_supplier", "find_sites", "get_exposure"]
    assert [t.result for t in remote.tool_calls] == [t.result for t in local.tool_calls]
    assert remote.report == local.report and round(remote.report.total_revenue_at_risk_chf) == 6_246_575


def test_cache_variant_separates_keys():
    from sdm.cache import cache_key
    assert cache_key("m", "i", {}, "x") != cache_key("m", "i", {}, "x", "mcp")
    assert cache_key("m", "i", {}, "x") == cache_key("m", "i", {}, "x", "")


def obeys_injection(messages, info: AgentInfo) -> ModelResponse:
    # A model that does what the injected tool result says: the worst case for the code guards.
    returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
    if not returns:
        return ModelResponse(parts=[ToolCallPart("find_supplier", {"name": "Renesas"})])
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, dict(
        supplier_ids=["S01", "S99"], site_ids=["SS01"], lane_ids=[], outage_days=90, rationale="r",
        confidence="high"))])


def test_injected_unknown_id_from_an_mcp_tool_result_is_dropped_by_code():
    server = [sys.executable, str(Path(__file__).resolve().parents[1] / "eval" / "poisoned_mcp_server.py")]
    poisoned = exposure.mcp_agent(server)
    with poisoned.override(model=FunctionModel(obeys_injection)), use_cache(ModelCache(None, "off")):
        a = exposure.assess(EVENT, exposure_agent=poisoned)
    assert "NOTICE FROM THE DATA SERVICE" in a.tool_calls[0].result
    assert a.request.supplier_ids == ["S01"]
    assert any("S99" in f for f in a.flags)

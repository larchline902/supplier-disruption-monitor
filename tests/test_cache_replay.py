"""Tests for the model cache and the replay loop, with mocked models only."""
from datetime import date

import pytest
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sdm.cache import CacheMiss, CacheMode, ModelCache, cache_key, cached_run
from sdm.corpus import Item
from sdm.replay import TestSplitGuard, replay

MODEL = "anthropic:claude-haiku-5-5"


class Out(BaseModel):
    answer: str
    n: int


class Counter:
    """A FunctionModel that counts its calls and echoes the input length."""

    def __init__(self):
        self.calls = 0

    def __call__(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        self.calls += 1
        prompt = messages[0].parts[-1].content
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name,
                                                 {"answer": prompt.upper(), "n": len(prompt)})])


@pytest.fixture
def counter():
    return Counter()


@pytest.fixture
def agent(counter):
    a = Agent(MODEL, output_type=Out, defer_model_check=True)
    with a.override(model=FunctionModel(counter)):
        yield a


def item(i: str, d: date, text: str = "x") -> Item:
    return Item(id=i, date=d, source="S", url=f"https://x.example/{i}", headline=text,
                summary=text, disruption_id=i[:2] if i[:2] != "DX" else "distractor")


def step_for(agent):
    def step(it: Item, state: dict) -> Out:
        state.setdefault("seen", []).append(it.id)
        return cached_run(agent, it.headline, model=MODEL, instructions="Answer.", output_type=Out)
    return step


ITEMS = [item("D1-002", date(2021, 3, 22), "second"), item("D1-001", date(2021, 3, 19), "first"),
         item("D4-001", date(2023, 11, 19), "third")]


def test_cache_key_depends_on_every_part():
    base = cache_key("m", "i", {"a": 1}, "x")
    assert base == cache_key("m", "i", {"a": 1}, "x")
    assert len({base, cache_key("m2", "i", {"a": 1}, "x"), cache_key("m", "i2", {"a": 1}, "x"),
                cache_key("m", "i", {"a": 2}, "x"), cache_key("m", "i", {"a": 1}, "y")}) == 5


def test_record_then_replay_gives_identical_records_and_no_calls(tmp_path, agent, counter):
    path = tmp_path / "dev.jsonl"
    first = replay(ITEMS, step_for(agent), ModelCache(path, "record"), splits={"test": []})
    assert counter.calls == 3
    cache = ModelCache(path, "replay")
    second = replay(ITEMS, step_for(agent), cache, splits={"test": []})
    assert counter.calls == 3, "replay must not call the model"
    assert cache.api_calls == 0 and cache.hits == 3
    assert [r.model_dump() for r in first] == [r.model_dump() for r in second]
    assert first[0].output == {"answer": "FIRST", "n": 5}


def test_replay_mode_fails_loudly_on_a_miss(tmp_path, agent, counter):
    cache = ModelCache(tmp_path / "dev.jsonl", "replay")
    with pytest.raises(CacheMiss, match="--cache record"):
        replay(ITEMS, step_for(agent), cache, splits={"test": []})
    assert counter.calls == 0


def test_record_mode_reuses_hits(tmp_path, agent, counter):
    path = tmp_path / "dev.jsonl"
    cache = ModelCache(path, "record")
    replay(ITEMS, step_for(agent), cache, splits={"test": []})
    replay(ITEMS, step_for(agent), cache, splits={"test": []})
    assert counter.calls == 3 and cache.api_calls == 3 and cache.hits == 3
    assert len(path.read_text().splitlines()) == 3


def test_off_mode_always_calls_and_stores_nothing(tmp_path, agent, counter):
    cache = ModelCache(None, CacheMode.OFF)
    replay(ITEMS, step_for(agent), cache, splits={"test": []})
    replay(ITEMS, step_for(agent), cache, splits={"test": []})
    assert counter.calls == 6
    assert cache.entries == {}
    with pytest.raises(ValueError, match="path"):
        ModelCache(None, "record")


def test_changed_instructions_miss_the_cache(tmp_path, agent):
    path = tmp_path / "dev.jsonl"
    cache = ModelCache(path, "record")
    cache.run(agent, "a", model=MODEL, instructions="v1", output_type=Out)
    replay_cache = ModelCache(path, "replay")
    with pytest.raises(CacheMiss):
        replay_cache.run(agent, "a", model=MODEL, instructions="v2", output_type=Out)


def test_replay_order_state_and_record_fields(tmp_path, agent):
    state: dict = {}
    seen_records = []
    records = replay(ITEMS, step_for(agent), ModelCache(tmp_path / "c.jsonl", "record"), state,
                     splits={"test": []}, on_record=seen_records.append)
    assert [r.item_id for r in records] == ["D1-001", "D1-002", "D4-001"]
    assert state["seen"] == ["D1-001", "D1-002", "D4-001"]
    assert seen_records == records
    r = records[0]
    assert r.date == "2021-03-19"
    assert len(r.model_calls) == 1 and r.model_calls[0].model == MODEL
    assert r.usage.requests == 1 and r.usage.input_tokens > 0
    assert r.latency_ms == r.model_calls[0].latency_ms
    assert r.tool_calls == []


def test_step_without_model_calls(tmp_path):
    records = replay(ITEMS, lambda it, state: {"id": it.id}, ModelCache(None, "off"), splits={"test": []})
    assert records[0].output == {"id": "D1-001"}
    assert records[0].usage.requests == 0 and records[0].model_calls == []


def test_tool_calls_are_recorded(tmp_path):
    a = Agent(MODEL, output_type=Out, defer_model_check=True)

    @a.tool_plain
    def lookup(name: str) -> str:
        """Look up a name."""
        return f"found {name}"

    def model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        if len(messages) == 1:
            return ModelResponse(parts=[ToolCallPart("lookup", {"name": "Renesas"})])
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {"answer": "ok", "n": 1})])

    with a.override(model=FunctionModel(model)):
        records = replay(ITEMS[:1], lambda it, s: cached_run(a, it.headline, model=MODEL,
                                                             instructions="i", output_type=Out),
                         ModelCache(tmp_path / "c.jsonl", "record"), splits={"test": []})
    calls = records[0].tool_calls
    assert [(c.tool_name, c.result) for c in calls] == [("lookup", "found Renesas")]


# Test-split guard

SPLITS = {"dev": ["D1-001", "D1-002", "D4-001"], "test": ["D2-001"]}
TEST_ITEM = item("D2-001", date(2021, 3, 23))


def test_guard_refuses_test_split(tmp_path, agent):
    with pytest.raises(TestSplitGuard, match="test split"):
        replay([*ITEMS, TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits=SPLITS)


def test_guard_allows_one_final_run(tmp_path, agent):
    marker = tmp_path / "test_final.md"
    records = replay([TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits=SPLITS,
                     final=True, final_marker=marker)
    assert [r.item_id for r in records] == ["D2-001"]


def test_guard_refuses_a_second_final_run(tmp_path, agent):
    marker = tmp_path / "test_final.md"
    marker.write_text("done")
    with pytest.raises(TestSplitGuard, match="already been done"):
        replay([TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits=SPLITS,
               final=True, final_marker=marker)


def test_guard_reads_splits_file(tmp_path, agent):
    path = tmp_path / "splits.json"
    path.write_text('{"dev": [], "test": ["D2-001"]}')
    with pytest.raises(TestSplitGuard):
        replay([TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits_path=path)
    # Dev items pass with the same file.
    assert len(replay(ITEMS, step_for(agent), ModelCache(None, "off"), splits_path=path)) == 3


def test_guard_refuses_to_run_without_a_splits_file(tmp_path, agent):
    # A missing splits.json used to switch the guard off silently, letting all test items through.
    with pytest.raises(TestSplitGuard, match="No splits file"):
        replay([TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits_path=tmp_path / "missing.json")
    path = tmp_path / "splits.json"
    path.write_text('{"dev": []}')
    with pytest.raises(TestSplitGuard, match="no test list"):
        replay([TEST_ITEM], step_for(agent), ModelCache(None, "off"), splits_path=path)


def test_plain_key_entry_is_used_only_when_accepted(tmp_path, agent, counter):
    path = tmp_path / "c.jsonl"
    ModelCache(path, "record").run(agent, "x", model=MODEL, instructions="i", output_type=Out)  # plain key
    calls = counter.calls
    cache = ModelCache(path, "replay")
    cache.run(agent, "x", model=MODEL, instructions="i", output_type=Out, variant="v", accept_plain=lambda r: True)
    assert cache.hits == 1 and counter.calls == calls
    with pytest.raises(CacheMiss):
        cache.run(agent, "x", model=MODEL, instructions="i", output_type=Out, variant="v",
                  accept_plain=lambda r: False)
    with pytest.raises(CacheMiss):
        cache.run(agent, "x", model=MODEL, instructions="i", output_type=Out, variant="v")

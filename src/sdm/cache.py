"""Model cache: every model run goes through here, so evaluations and demos can replay
recorded outputs with zero API calls.

The key is a hash of model name, instructions, output schema and input text, plus a variant
where the output also depends on something else (the tool transport, the follow-up's history).
Entries are JSONL under data/cache/, one file per split, and are committed.

Modes:
- replay: return the stored output; a miss raises CacheMiss and no API call is made.
- record: return the stored output if there is one, else call the model and store it.
- off: always call the model, store nothing.
"""
import hashlib
import json
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.messages import ModelRequest, ModelResponse, ToolCallPart, ToolReturnPart
from pydantic_ai.usage import UsageLimits

from sdm.paths import DATA_DIR

CACHE_DIR = DATA_DIR / "cache"


class CacheMode(StrEnum):
    REPLAY = "replay"
    RECORD = "record"
    OFF = "off"


class CacheMiss(RuntimeError):
    """Raised in replay mode when an output was never recorded."""


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(input_tokens=self.input_tokens + other.input_tokens,
                     output_tokens=self.output_tokens + other.output_tokens,
                     requests=self.requests + other.requests)


class ToolCall(BaseModel):
    tool_name: str
    args: str
    result: str | None = None


class CallRecord(BaseModel):
    """One model run as stored in the cache."""

    key: str
    model: str
    input_preview: str = Field(description="First 120 characters of the input, for humans.")
    output: Any
    usage: Usage
    latency_ms: int = Field(description="Wall time of the original call; replayed as recorded.")
    tool_calls: list[ToolCall] = Field(default_factory=list)


def cache_key(model: str, instructions: str, output_schema: dict, input_text: str, variant: str = "") -> str:
    """variant separates runs that differ in something else than these four, for example the
    tool transport (in-process or MCP). Empty for the normal runs, so their keys stay stable."""
    fields = {"model": model, "instructions": instructions, "output_schema": output_schema, "input": input_text}
    if variant:
        fields["variant"] = variant
    payload = json.dumps(fields, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ModelCache:
    def __init__(self, path: Path | None, mode: CacheMode | str = CacheMode.RECORD, *,
                 model_override: str | None = None):
        self.mode = CacheMode(mode)
        if self.mode is not CacheMode.OFF and path is None:
            raise ValueError("A cache file path is needed unless mode is off.")
        self.path = path
        self.model_override = model_override
        self.entries: dict[str, CallRecord] = {}
        self.api_calls = 0
        self.hits = 0
        if path is not None and path.exists():
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        record = CallRecord.model_validate_json(line)
                        self.entries[record.key] = record

    @classmethod
    def for_split(cls, split: str, mode: CacheMode | str, cache_dir: Path = CACHE_DIR) -> "ModelCache":
        return cls(cache_dir / f"{split}.jsonl", mode)

    def get(self, key: str) -> CallRecord | None:
        if self.mode is CacheMode.OFF:
            return None
        return self.entries.get(key)

    def put(self, record: CallRecord) -> None:
        if self.mode is CacheMode.OFF or record.key in self.entries:
            return
        self.entries[record.key] = record
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(record.model_dump_json() + "\n")

    def run[T: BaseModel](self, agent: Agent, input_text: str, *, model: str, instructions: str,
                          output_type: type[T], usage_limits: UsageLimits | None = None,
                          variant: str = "",
                          accept_plain: Callable[[CallRecord], bool] | None = None) -> tuple[T, CallRecord]:
        """Run the agent once for input_text, through the cache.

        Model errors (API errors, budget trips) propagate to the caller and nothing is stored.
        The returned output is always rebuilt from its stored JSON, so a recorded run and a
        replayed run give identical outputs.

        accept_plain: with a variant, an entry stored under the key without the variant (recorded
        before the variant was added) is used too, but only if accept_plain(entry) is true.
        """
        model = self.model_override or model
        schema = output_type.model_json_schema()
        key = cache_key(model, instructions, schema, input_text, variant)
        hit = self.get(key)
        if hit is None and variant and accept_plain is not None:
            plain = self.get(cache_key(model, instructions, schema, input_text))
            hit = plain if plain is not None and accept_plain(plain) else None
        if hit is not None:
            self.hits += 1
            return output_type.model_validate(hit.output), hit
        if self.mode is CacheMode.REPLAY:
            raise CacheMiss(f"No cached output for key {key[:12]} (model {model}, input "
                            f"{input_text[:60]!r}). Run once with --cache record.")
        start = time.perf_counter()
        self.api_calls += 1
        result = agent.run_sync(input_text, model=self.model_override, instructions=instructions,
                                usage_limits=usage_limits)
        latency_ms = round((time.perf_counter() - start) * 1000)
        usage = result.usage
        record = CallRecord(
            key=key, model=model, input_preview=input_text[:120],
            output=result.output.model_dump(mode="json"),
            usage=Usage(input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
                        requests=usage.requests),
            latency_ms=latency_ms, tool_calls=tool_calls_from(result.all_messages()))
        self.put(record)
        return output_type.model_validate(record.output), record


def tool_calls_from(messages: list) -> list[ToolCall]:
    """Function tool calls with their results, in order. Output tool calls are left out."""
    results = {p.tool_call_id: p.model_response_str() for m in messages if isinstance(m, ModelRequest)
               for p in m.parts if isinstance(p, ToolReturnPart)}
    return [ToolCall(tool_name=p.tool_name, args=p.args_as_json_str(), result=results.get(p.tool_call_id))
            for m in messages if isinstance(m, ModelResponse) for p in m.parts
            if isinstance(p, ToolCallPart) and not p.tool_name.startswith("final_result")]


# The replay loop sets the active cache and collects the calls made for each item.
_active_cache: ContextVar[ModelCache | None] = ContextVar("active_cache", default=None)
_call_log: ContextVar[list[CallRecord] | None] = ContextVar("call_log", default=None)


@contextmanager
def use_cache(cache: ModelCache) -> Iterator[ModelCache]:
    token = _active_cache.set(cache)
    try:
        yield cache
    finally:
        _active_cache.reset(token)


@contextmanager
def collect_calls() -> Iterator[list[CallRecord]]:
    calls: list[CallRecord] = []
    token = _call_log.set(calls)
    try:
        yield calls
    finally:
        _call_log.reset(token)


def cached_call[T: BaseModel](agent: Agent, input_text: str, *, model: str, instructions: str,
                              output_type: type[T], usage_limits: UsageLimits | None = None,
                              variant: str = "",
                              accept_plain: Callable[[CallRecord], bool] | None = None) -> tuple[T, CallRecord]:
    """Run an agent through the active cache (or straight to the model if none is active)
    and log the call for the replay record. Returns the output and the stored call record."""
    cache = _active_cache.get() or ModelCache(None, CacheMode.OFF)
    output, record = cache.run(agent, input_text, model=model, instructions=instructions,
                               output_type=output_type, usage_limits=usage_limits, variant=variant,
                               accept_plain=accept_plain)
    log = _call_log.get()
    if log is not None:
        log.append(record)
    return output, record


def cached_run[T: BaseModel](agent: Agent, input_text: str, *, model: str, instructions: str,
                             output_type: type[T], usage_limits: UsageLimits | None = None) -> T:
    """cached_call without the record. This is how steps call models."""
    return cached_call(agent, input_text, model=model, instructions=instructions,
                       output_type=output_type, usage_limits=usage_limits)[0]

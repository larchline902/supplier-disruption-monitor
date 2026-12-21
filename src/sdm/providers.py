"""Provider selection for new articles, shared by the app and the CLI."""
import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    label: str
    key_env: str
    model: str | None = None  # Anthropic uses the workflow's existing model at each step.


PROVIDERS = {
    "anthropic": Provider("Anthropic", "ANTHROPIC_API_KEY"),
    "openai": Provider("OpenAI", "OPENAI_API_KEY", "openai:gpt-5.4-mini"),
    "gemini": Provider("Gemini", "GOOGLE_API_KEY", "google:gemini-3.5-flash-lite"),
}


def selected_provider(env: Mapping[str, str] | None = None) -> Provider:
    env = os.environ if env is None else env
    name = env.get("SDM_PROVIDER", "").strip().lower() or "anthropic"
    if name not in PROVIDERS:
        raise ValueError(f"Set SDM_PROVIDER to one of: {', '.join(PROVIDERS)}.")
    return PROVIDERS[name]

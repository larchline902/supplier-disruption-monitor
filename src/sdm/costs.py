"""Model prices and cost of a call. One place, so the pipeline and the evaluation agree."""
from sdm.cache import Usage

# USD per million tokens (input, output), checked 27 Oct 2026. Haiku 5.5 prices hold up to
# 100k prompt tokens, far above what one item or note uses.
PRICES_USD_PER_MTOK: dict[str, tuple[float, float]] = {
    "anthropic:claude-haiku-5-5": (0.10, 0.50),
    "anthropic:claude-sonnet-5-5": (2.00, 10.00),
    # Standard paid tiers for the optional live models, checked 4 Dec 2026.
    "openai:gpt-5.4-mini": (0.75, 4.50),
    "google:gemini-3.5-flash-lite": (0.30, 2.50),
}


def cost_usd(model: str, usage: Usage) -> float:
    """Cost of the tokens in usage. Raises KeyError for a model without a price."""
    price_in, price_out = PRICES_USD_PER_MTOK[model]
    return (usage.input_tokens * price_in + usage.output_tokens * price_out) / 1e6

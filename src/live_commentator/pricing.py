from dataclasses import dataclass

TOKENS_PER_MILLION = 1_000_000


@dataclass(frozen=True)
class ModelPrice:
    input_per_million: float
    output_per_million: float


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int  # all input tokens, including the two cache counters below
    output_tokens: int
    thinking_tokens: int
    cached_tokens: int = 0  # read from the prompt cache at a discount
    cache_write_tokens: int = 0  # stored in the prompt cache by this call


def cost_usd(
    input_tokens: int,
    output_tokens: int,
    thinking_tokens: int,
    price: ModelPrice,
) -> float:
    input_cost = input_tokens * price.input_per_million
    output_cost = (output_tokens + thinking_tokens) * price.output_per_million
    return (input_cost + output_cost) / TOKENS_PER_MILLION

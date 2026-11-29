from dataclasses import dataclass

TOKENS_PER_MILLION = 1_000_000


@dataclass(frozen=True)
class ModelPrice:
    input_per_million: float
    output_per_million: float


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int
    output_tokens: int
    thinking_tokens: int


def cost_usd(
    input_tokens: int,
    output_tokens: int,
    thinking_tokens: int,
    price: ModelPrice,
) -> float:
    input_cost = input_tokens * price.input_per_million
    output_cost = (output_tokens + thinking_tokens) * price.output_per_million
    return (input_cost + output_cost) / TOKENS_PER_MILLION

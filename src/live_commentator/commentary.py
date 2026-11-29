from dataclasses import dataclass

from live_commentator.pricing import TokenUsage


@dataclass(frozen=True)
class Commentary:
    text: str
    model: str
    usage: TokenUsage
    cost_usd: float

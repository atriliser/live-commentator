import os
from dataclasses import dataclass

from google.genai import types

from live_commentator.pricing import ModelPrice, TokenUsage


@dataclass(frozen=True)
class GeminiSettings:
    model: str
    price: ModelPrice


def load_gemini_settings() -> GeminiSettings:
    return GeminiSettings(
        model=os.environ["GEMINI_MODEL"],
        price=ModelPrice(
            input_per_million=float(os.environ["GEMINI_INPUT_PRICE_PER_MILLION"]),
            output_per_million=float(os.environ["GEMINI_OUTPUT_PRICE_PER_MILLION"]),
        ),
    )


def is_publishable(finish_reason: types.FinishReason | None) -> bool:
    return finish_reason == types.FinishReason.STOP


def read_usage(usage: types.GenerateContentResponseUsageMetadata | None) -> TokenUsage:
    if usage is None:
        return TokenUsage(0, 0, 0)

    input_tokens = (
        usage.prompt_token_count if usage.prompt_token_count is not None else 0
    )
    output_tokens = (
        usage.candidates_token_count if usage.candidates_token_count is not None else 0
    )
    thinking_tokens = (
        usage.thoughts_token_count if usage.thoughts_token_count is not None else 0
    )

    return TokenUsage(input_tokens, output_tokens, thinking_tokens)

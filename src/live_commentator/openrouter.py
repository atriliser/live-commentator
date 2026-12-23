import os
from dataclasses import dataclass

from openai import AsyncOpenAI, OpenAI
from openai.types import CompletionUsage

from live_commentator.commentary import (
    RESPONSE_SCHEMA,
    SYSTEM_INSTRUCTION,
    Commentary,
    parse_draft,
)
from live_commentator.pricing import ModelPrice, TokenUsage, cost_usd

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class OpenRouterSettings:
    model: str
    price: ModelPrice


def load_openrouter_settings() -> OpenRouterSettings:
    return OpenRouterSettings(
        model=os.environ["OPENROUTER_MODEL"],
        price=ModelPrice(
            input_per_million=float(os.environ["OPENROUTER_INPUT_PRICE_PER_MILLION"]),
            output_per_million=float(os.environ["OPENROUTER_OUTPUT_PRICE_PER_MILLION"]),
        ),
    )


def create_openrouter_client() -> OpenAI:
    """Sync client for one-off scripts and diagnostics."""
    return OpenAI(
        base_url=OPENROUTER_BASE_URL, api_key=os.environ["OPENROUTER_API_KEY"]
    )


def create_async_openrouter_client() -> AsyncOpenAI:
    """Async client for OpenRouterCommentator and the commentator service."""
    return AsyncOpenAI(
        base_url=OPENROUTER_BASE_URL, api_key=os.environ["OPENROUTER_API_KEY"]
    )


def is_publishable(finish_reason: str | None) -> bool:
    return finish_reason == "stop"


def read_usage(usage: CompletionUsage | None) -> TokenUsage:
    if usage is None:
        return TokenUsage(0, 0, 0)

    details = usage.completion_tokens_details
    reasoning_tokens = (
        details.reasoning_tokens
        if details is not None and details.reasoning_tokens is not None
        else 0
    )

    return TokenUsage(
        input_tokens=usage.prompt_tokens,
        output_tokens=usage.completion_tokens - reasoning_tokens,
        thinking_tokens=reasoning_tokens,
    )


def read_cost(usage: CompletionUsage | None) -> float | None:
    if usage is None or usage.model_extra is None:
        return None

    cost = usage.model_extra.get("cost")
    if isinstance(cost, (int, float)):
        return float(cost)
    return None


class OpenRouterCommentator:
    def __init__(self, client: AsyncOpenAI, settings: OpenRouterSettings) -> None:
        self._client = client
        self._settings = settings

    async def comment_on(
        self, event: str, max_output_tokens: int = 200
    ) -> Commentary | None:
        response = await self._client.chat.completions.create(
            model=self._settings.model,
            messages=[
                {"role": "system", "content": SYSTEM_INSTRUCTION},
                {"role": "user", "content": event},
            ],
            max_tokens=max_output_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "commentary_draft", "schema": RESPONSE_SCHEMA},
            },
        )

        choice = response.choices[0] if response.choices else None
        if choice is None or not is_publishable(choice.finish_reason):
            return None

        draft = parse_draft(choice.message.content)
        if draft is None:
            return None

        usage = read_usage(response.usage)
        # Actual charge from OpenRouter; estimate from configured prices if absent
        cost = read_cost(response.usage)
        if cost is None:
            cost = cost_usd(
                usage.input_tokens,
                usage.output_tokens,
                usage.thinking_tokens,
                self._settings.price,
            )
        return Commentary(
            text=draft.text,
            importance=draft.importance,
            model=self._settings.model,
            usage=usage,
            cost_usd=cost,
        )

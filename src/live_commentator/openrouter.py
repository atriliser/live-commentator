import os
from dataclasses import dataclass
from typing import cast

from openai import AsyncOpenAI, OpenAI
from openai.types import CompletionUsage
from openai.types.chat import (
    ChatCompletionContentPartTextParam,
    ChatCompletionSystemMessageParam,
)

from live_commentator.commentary import (
    RESPONSE_SCHEMA,
    SYSTEM_INSTRUCTION,
    Commentary,
    parse_draft,
)
from live_commentator.pricing import ModelPrice, TokenUsage, cost_usd

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
# OpenRouter keeps one session on one provider. Without it every new event looks
# like a new conversation and may go to a provider with a cold cache.
SESSION_ID = "live-commentator"


@dataclass(frozen=True)
class OpenRouterSettings:
    model: str
    price: ModelPrice
    cache_prompt: bool = False


def load_openrouter_settings() -> OpenRouterSettings:
    return OpenRouterSettings(
        model=os.environ["OPENROUTER_MODEL"],
        price=ModelPrice(
            input_per_million=float(os.environ["OPENROUTER_INPUT_PRICE_PER_MILLION"]),
            output_per_million=float(os.environ["OPENROUTER_OUTPUT_PRICE_PER_MILLION"]),
        ),
        cache_prompt=True,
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


def build_system_message(
    prompt: str, cache_prompt: bool
) -> ChatCompletionSystemMessageParam:
    if not cache_prompt:
        return {"role": "system", "content": prompt}

    # cache_control is an OpenRouter/Anthropic field, unknown to the OpenAI types.
    # It marks the end of the cached part: everything up to this block.
    block = cast(
        ChatCompletionContentPartTextParam,
        {"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}},
    )
    return {"role": "system", "content": [block]}


def read_usage(usage: CompletionUsage | None) -> TokenUsage:
    if usage is None:
        return TokenUsage(0, 0, 0)

    details = usage.completion_tokens_details
    reasoning_tokens = (
        details.reasoning_tokens
        if details is not None and details.reasoning_tokens is not None
        else 0
    )
    prompt_details = usage.prompt_tokens_details

    return TokenUsage(
        input_tokens=usage.prompt_tokens,
        output_tokens=usage.completion_tokens - reasoning_tokens,
        thinking_tokens=reasoning_tokens,
        cached_tokens=(prompt_details.cached_tokens or 0) if prompt_details else 0,
        cache_write_tokens=(
            (prompt_details.cache_write_tokens or 0) if prompt_details else 0
        ),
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
                build_system_message(SYSTEM_INSTRUCTION, self._settings.cache_prompt),
                {"role": "user", "content": event},
            ],
            max_tokens=max_output_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "commentary_draft", "schema": RESPONSE_SCHEMA},
            },
            extra_body={"session_id": SESSION_ID},
        )

        choice = response.choices[0] if response.choices else None
        if choice is None or not is_publishable(choice.finish_reason):
            return None

        draft = parse_draft(choice.message.content)
        if draft is None:
            return None

        usage = read_usage(response.usage)
        # Actual charge from OpenRouter, cache discount included.
        # The fallback estimate ignores the discount, so it can be too high.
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

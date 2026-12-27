import asyncio
from typing import Any

import pytest
from google.adk.models.lite_llm import LiteLLMClient
from litellm import ModelResponse

from live_commentator.adk_commentator import AdkCommentator
from live_commentator.commentary import SYSTEM_INSTRUCTION, Commentary
from live_commentator.openrouter import OpenRouterSettings
from live_commentator.pricing import ModelPrice, TokenUsage

SETTINGS = OpenRouterSettings(
    model="anthropic/claude-haiku-5.5",
    price=ModelPrice(input_per_million=0.10, output_per_million=0.50),
    cache_prompt=True,
)


def make_response(
    content: str, finish_reason: str = "stop", reasoning: str | None = None
) -> ModelResponse:
    return ModelResponse(
        model=SETTINGS.model,
        choices=[
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content,
                    "reasoning_content": reasoning,
                },
                "finish_reason": finish_reason,
            }
        ],
        usage={
            "prompt_tokens": 1200,
            "completion_tokens": 50,
            "total_tokens": 1250,
            "cost": 0.00007,
            "prompt_tokens_details": {"cached_tokens": 900, "cache_write_tokens": 20},
        },
    )


@pytest.fixture
def requests(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Requests the agent sent. The network call is replaced with a fake answer."""
    sent: list[dict[str, Any]] = []

    async def fake_acompletion(
        self: LiteLLMClient, model: Any, messages: Any, tools: Any, **kwargs: Any
    ) -> ModelResponse:
        sent.append({"model": model, "messages": messages, **kwargs})
        return make_response('{"text": "What a goal!", "importance": 5}')

    monkeypatch.setattr(LiteLLMClient, "acompletion", fake_acompletion)
    return sent


def test_agent_answer_becomes_commentary(requests: list[dict[str, Any]]) -> None:
    result = asyncio.run(AdkCommentator(SETTINGS).comment_on("Goal"))

    assert result == Commentary(
        text="What a goal!",
        importance=5,
        model=SETTINGS.model,
        usage=TokenUsage(1200, 50, 0, cached_tokens=900, cache_write_tokens=20),
        cost_usd=0.00007,
    )


def test_request_goes_to_openrouter_with_cached_prompt(
    requests: list[dict[str, Any]],
) -> None:
    asyncio.run(AdkCommentator(SETTINGS).comment_on("Goal"))

    [request] = requests
    assert request["model"] == "openrouter/anthropic/claude-haiku-5.5"
    assert SYSTEM_INSTRUCTION in str(request["messages"][0]["content"])
    assert request["cache_control_injection_points"] == [
        {"location": "message", "role": "system"}
    ]


def test_request_turns_thinking_off(requests: list[dict[str, Any]]) -> None:
    asyncio.run(AdkCommentator(SETTINGS).comment_on("Goal"))

    assert requests[0]["extra_body"]["reasoning"] == {"enabled": False}


def test_thoughts_are_not_part_of_the_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_acompletion(*args: Any, **kwargs: Any) -> ModelResponse:
        return make_response(
            '{"text": "What a goal!", "importance": 5}',
            reasoning="The event is a goal, so the importance is 5.",
        )

    monkeypatch.setattr(LiteLLMClient, "acompletion", fake_acompletion)

    result = asyncio.run(AdkCommentator(SETTINGS).comment_on("Goal"))

    assert result is not None
    assert result.text == "What a goal!"


def test_agent_does_not_see_previous_events(requests: list[dict[str, Any]]) -> None:
    async def run() -> None:
        commentator = AdkCommentator(SETTINGS)
        await commentator.comment_on("First event")
        await commentator.comment_on("Second event")

    asyncio.run(run())

    assert "First event" not in str(requests[1]["messages"])


def test_truncated_answer_is_not_published(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_acompletion(*args: Any, **kwargs: Any) -> ModelResponse:
        return make_response('{"text": "What a', finish_reason="length")

    monkeypatch.setattr(LiteLLMClient, "acompletion", fake_acompletion)

    assert asyncio.run(AdkCommentator(SETTINGS).comment_on("Goal")) is None

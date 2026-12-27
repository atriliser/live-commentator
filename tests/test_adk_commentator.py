import asyncio
import json
from typing import Any

import pytest
from google.adk.models.lite_llm import LiteLLMClient
from litellm import ModelResponse

from live_commentator.adk_agents import CRITIQUE_INSTRUCTION
from live_commentator.adk_commentator import AdkCommentator
from live_commentator.commentary import SYSTEM_INSTRUCTION, Commentary
from live_commentator.openrouter import OpenRouterSettings
from live_commentator.pricing import ModelPrice, TokenUsage

SETTINGS = OpenRouterSettings(
    model="anthropic/claude-haiku-5.5",
    price=ModelPrice(input_per_million=0.10, output_per_million=0.50),
    cache_prompt=True,
)
EVENT = "65' - Kylian Mbappé (France) scores. Score: France 4 - 1 Croatia."


def critique(quote: str, reason: str, verdict: str) -> str:
    detail = {"quote": quote, "reason": reason, "verdict": verdict}
    return json.dumps({"details": [detail]})


NO_PROBLEMS = json.dumps({"details": []})
WRONG_LEAD = critique("four goals up", "France lead by 3", "invented")


def draft(text: str) -> str:
    return json.dumps({"text": text, "importance": 5})


class FakeModel:
    """Replays prepared answers, one per call, and remembers the requests."""

    def __init__(self) -> None:
        self.answers: list[str] = []
        self.thought: str | None = None
        self.requests: list[dict[str, Any]] = []

    def system(self, call: int) -> str:
        return str(self.requests[call]["messages"][0]["content"])

    def user(self, call: int) -> str:
        """Everything after the system message."""
        return str(self.requests[call]["messages"][1:])

    def answer(self, request: dict[str, Any]) -> ModelResponse:
        self.requests.append(request)
        return ModelResponse(
            model=SETTINGS.model,
            choices=[
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": self.answers.pop(0),
                        "reasoning_content": self.thought,
                    },
                    "finish_reason": "stop",
                }
            ],
            usage={
                "prompt_tokens": 1000,
                "completion_tokens": 50,
                "total_tokens": 1050,
                "cost": 0.25,
                "prompt_tokens_details": {
                    "cached_tokens": 900,
                    "cache_write_tokens": 20,
                },
            },
        )


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    fake = FakeModel()

    async def fake_acompletion(
        self: LiteLLMClient, model: Any, messages: Any, tools: Any, **kwargs: Any
    ) -> ModelResponse:
        return fake.answer({"model": model, "messages": messages, **kwargs})

    monkeypatch.setattr(LiteLLMClient, "acompletion", fake_acompletion)
    return fake


def comment_on(event: str) -> Commentary | None:
    return asyncio.run(AdkCommentator(SETTINGS).comment_on(event))


def test_approved_sentence_is_published_with_total_usage(model: FakeModel) -> None:
    model.answers = [draft("What a goal!"), NO_PROBLEMS]

    assert comment_on(EVENT) == Commentary(
        text="What a goal!",
        importance=5,
        model=SETTINGS.model,
        usage=TokenUsage(2000, 100, 0, cached_tokens=1800, cache_write_tokens=40),
        cost_usd=0.5,
    )


def test_critique_sees_event_and_sentence(model: FakeModel) -> None:
    model.answers = [draft("What a goal!"), NO_PROBLEMS]

    comment_on(EVENT)

    assert SYSTEM_INSTRUCTION in model.system(0)
    assert CRITIQUE_INSTRUCTION in model.system(1)
    assert EVENT in model.user(1)
    assert "What a goal!" in model.user(1)


def test_invented_detail_goes_back_for_a_rewrite(model: FakeModel) -> None:
    model.answers = [
        draft("France go four goals up!"),
        WRONG_LEAD,
        draft("France lead by three!"),
        NO_PROBLEMS,
    ]

    result = comment_on(EVENT)

    assert result is not None
    assert result.text == "France lead by three!"
    assert result.cost_usd == 1.0
    assert SYSTEM_INSTRUCTION in model.system(2)
    assert EVENT in model.user(2)
    assert "France go four goals up!" in model.user(2)
    assert "France lead by 3" in model.user(2)


def test_supported_detail_is_not_a_problem(model: FakeModel) -> None:
    supported = critique("ahead 4-1", "France lead by 3, no problem", "supported")
    model.answers = [draft("France are ahead 4-1!"), supported]

    result = comment_on(EVENT)

    assert result is not None
    assert result.text == "France are ahead 4-1!"
    assert len(model.requests) == 2


def test_hosts_are_rejected_even_if_the_critique_agent_misses_them(
    model: FakeModel,
) -> None:
    model.answers = [
        draft("The hosts lead 4-1!"),
        NO_PROBLEMS,
        draft("France lead 4-1!"),
        NO_PROBLEMS,
    ]

    result = comment_on(EVENT)

    assert result is not None
    assert result.text == "France lead 4-1!"


def test_sentence_rejected_twice_is_replaced_with_event_text(model: FakeModel) -> None:
    model.answers = [draft("First"), WRONG_LEAD, draft("Second"), WRONG_LEAD]

    result = comment_on(EVENT)

    assert result is not None
    assert result.text == EVENT
    assert result.importance == 5
    assert len(model.requests) == 4


def test_every_request_is_cached_and_without_thinking(model: FakeModel) -> None:
    model.answers = [draft("What a goal!"), NO_PROBLEMS]

    comment_on(EVENT)

    for request in model.requests:
        assert request["model"] == "openrouter/anthropic/claude-haiku-5.5"
        assert request["extra_body"]["reasoning"] == {"enabled": False}
        assert request["cache_control_injection_points"] == [
            {"location": "message", "role": "system"}
        ]


def test_thoughts_are_not_part_of_the_answer(model: FakeModel) -> None:
    model.thought = "The event is a goal."
    model.answers = [draft("What a goal!"), NO_PROBLEMS]

    result = comment_on(EVENT)

    assert result is not None
    assert result.text == "What a goal!"


def test_agents_do_not_see_previous_events(model: FakeModel) -> None:
    model.answers = [draft("One"), NO_PROBLEMS, draft("Two"), NO_PROBLEMS]

    async def run() -> None:
        commentator = AdkCommentator(SETTINGS)
        await commentator.comment_on("First event")
        await commentator.comment_on("Second event")

    asyncio.run(run())

    assert "First event" not in model.user(2)
    assert "First event" not in model.user(3)


def test_truncated_answer_is_not_published(model: FakeModel) -> None:
    model.answers = ['{"text": "What a']

    assert comment_on(EVENT) is None

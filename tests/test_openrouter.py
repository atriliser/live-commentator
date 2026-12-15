import pytest
from openai.types import CompletionUsage
from openai.types.completion_usage import CompletionTokensDetails

from live_commentator.openrouter import read_cost, read_usage
from live_commentator.pricing import TokenUsage


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (None, TokenUsage(0, 0, 0)),
        (
            CompletionUsage(prompt_tokens=74, completion_tokens=56, total_tokens=130),
            TokenUsage(74, 56, 0),
        ),
        (
            CompletionUsage(
                prompt_tokens=74,
                completion_tokens=56,
                total_tokens=130,
                completion_tokens_details=CompletionTokensDetails(),
            ),
            TokenUsage(74, 56, 0),
        ),
        (
            CompletionUsage(
                prompt_tokens=47,
                completion_tokens=100,
                total_tokens=147,
                completion_tokens_details=CompletionTokensDetails(reasoning_tokens=80),
            ),
            TokenUsage(47, 20, 80),
        ),
        (
            CompletionUsage(
                prompt_tokens=47,
                completion_tokens=80,
                total_tokens=127,
                completion_tokens_details=CompletionTokensDetails(reasoning_tokens=80),
            ),
            TokenUsage(47, 0, 80),
        ),
    ],
)
def test_read_usage(usage: CompletionUsage | None, expected: TokenUsage) -> None:
    assert read_usage(usage) == expected


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (None, None),
        (
            CompletionUsage(prompt_tokens=78, completion_tokens=29, total_tokens=107),
            None,
        ),
        (
            CompletionUsage.model_validate(
                {
                    "prompt_tokens": 78,
                    "completion_tokens": 29,
                    "total_tokens": 107,
                    "cost": 6.22e-06,
                }
            ),
            6.22e-06,
        ),
        (
            CompletionUsage.model_validate(
                {
                    "prompt_tokens": 78,
                    "completion_tokens": 29,
                    "total_tokens": 107,
                    "cost": "abc",
                }
            ),
            None,
        ),
    ],
)
def test_read_cost(usage: CompletionUsage | None, expected: float | None) -> None:
    assert read_cost(usage) == expected

import pytest
from openai.types import CompletionUsage
from openai.types.completion_usage import CompletionTokensDetails

from live_commentator.openrouter import read_usage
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

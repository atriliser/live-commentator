import pytest
from google.genai import types

from live_commentator.gemini import is_publishable, read_usage
from live_commentator.pricing import TokenUsage


@pytest.mark.parametrize(
    ("finish_reason", "expected"),
    [
        (types.FinishReason.STOP, True),
        (types.FinishReason.MAX_TOKENS, False),
        (types.FinishReason.SAFETY, False),
        (None, False),
    ],
)
def test_is_publishable(
    finish_reason: types.FinishReason | None, expected: bool
) -> None:
    assert is_publishable(finish_reason) is expected


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (None, TokenUsage(0, 0, 0)),
        (
            types.GenerateContentResponseUsageMetadata(
                prompt_token_count=None,
                candidates_token_count=1,
                thoughts_token_count=1,
            ),
            TokenUsage(0, 1, 1),
        ),
        (
            types.GenerateContentResponseUsageMetadata(
                prompt_token_count=1,
                candidates_token_count=None,
                thoughts_token_count=1,
            ),
            TokenUsage(1, 0, 1),
        ),
        (
            types.GenerateContentResponseUsageMetadata(
                prompt_token_count=1,
                candidates_token_count=1,
                thoughts_token_count=None,
            ),
            TokenUsage(1, 1, 0),
        ),
        (
            types.GenerateContentResponseUsageMetadata(
                prompt_token_count=47, candidates_token_count=27, thoughts_token_count=5
            ),
            TokenUsage(47, 27, 5),
        ),
    ],
)
def test_read_usage(
    usage: types.GenerateContentResponseUsageMetadata | None, expected: TokenUsage
) -> None:
    assert read_usage(usage) == expected

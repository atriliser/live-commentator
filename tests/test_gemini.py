import pytest
from google.genai import types

from live_commentator.gemini import is_publishable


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

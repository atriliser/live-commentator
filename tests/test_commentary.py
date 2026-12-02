import pytest
from pydantic import ValidationError

from live_commentator.commentary import CommentaryDraft, parse_draft


def test_valid_draft_is_parsed() -> None:
    draft = CommentaryDraft.model_validate_json(
        '{"text": "Mbappe scores a stunner!", "importance": 5}'
    )
    assert draft == CommentaryDraft(text="Mbappe scores a stunner!", importance=5)


def test_importance_above_5_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CommentaryDraft.model_validate_json(
            '{"text": "Mbappe scores a stunner!", "importance": 7}'
        )


def test_parse_draft_valid() -> None:
    draft = parse_draft('{"text": "Mbappe scores a stunner!", "importance": 5}')
    assert draft == CommentaryDraft(text="Mbappe scores a stunner!", importance=5)


@pytest.mark.parametrize(
    "raw",
    [
        None,
        '{"text": "Absolute thun',
        "Wow, what a goal!",
        '{"text": "", "importance": 3}',
        '{"text": "Goal!", "importance": 0}',
        '{"text": "Goal!"}',
    ],
)
def test_parse_draft_invalid_returns_none(raw: str | None) -> None:
    assert parse_draft(raw) is None

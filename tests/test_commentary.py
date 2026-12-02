import pytest
from pydantic import ValidationError

from live_commentator.commentary import CommentaryDraft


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

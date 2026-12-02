from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from live_commentator.pricing import TokenUsage


@dataclass(frozen=True)
class Commentary:
    text: str
    model: str
    usage: TokenUsage
    cost_usd: float


class CommentaryDraft(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str = Field(min_length=1)
    importance: int = Field(ge=1, le=5)


def parse_draft(raw: str | None) -> CommentaryDraft | None:
    if raw is None:
        return None

    try:
        return CommentaryDraft.model_validate_json(raw)
    except ValidationError:
        return None

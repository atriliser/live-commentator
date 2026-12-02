from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from live_commentator.pricing import TokenUsage


@dataclass(frozen=True)
class Commentary:
    text: str
    importance: int
    model: str
    usage: TokenUsage
    cost_usd: float


class CommentaryDraft(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str = Field(
        min_length=1,
        description="One short, energetic sentence of live commentary.",
    )
    importance: int = Field(
        ge=1,
        le=5,
        description=(
            "How important the event is: 1 = routine (pass, ball receipt), "
            "3 = notable (shot, foul, card), 5 = decisive (goal, red card)."
        ),
    )


def parse_draft(raw: str | None) -> CommentaryDraft | None:
    if raw is None:
        return None

    try:
        return CommentaryDraft.model_validate_json(raw)
    except ValidationError:
        return None

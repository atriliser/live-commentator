from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from live_commentator.pricing import TokenUsage
from live_commentator.prompts import load_prompt


@dataclass(frozen=True)
class Commentary:
    text: str
    importance: int
    model: str
    usage: TokenUsage
    cost_usd: float


class Commentator(Protocol):
    async def comment_on(
        self, event: str, max_output_tokens: int = 200
    ) -> Commentary | None: ...


class CommentaryDraft(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Rules live in the prompt; descriptions only name the fields
    text: str = Field(min_length=1, description="One sentence of live commentary.")
    importance: int = Field(
        ge=1, le=5, description="Importance on the scale from the instructions."
    )


def parse_draft(raw: str | None) -> CommentaryDraft | None:
    if raw is None:
        return None

    try:
        return CommentaryDraft.model_validate_json(raw)
    except ValidationError:
        return None


SYSTEM_INSTRUCTION = load_prompt("commentator_v2")
RESPONSE_SCHEMA = CommentaryDraft.model_json_schema()

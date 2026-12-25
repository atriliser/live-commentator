from pydantic import BaseModel, ConfigDict

from live_commentator.commentary import Commentary
from live_commentator.statsbomb.models import StatsBombEvent


class MatchEventMessage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    match_id: int
    event: StatsBombEvent


class CommentaryMessage(BaseModel):
    """LLM commentary on one match event, linked to it by event_id."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    match_id: int
    event_id: str
    commentary: Commentary

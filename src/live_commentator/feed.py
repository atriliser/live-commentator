"""Items of the SSE feed: what the browser receives, separate from Kafka messages."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from live_commentator.commentary import Commentary
from live_commentator.messages import CommentaryMessage, MatchEventMessage
from live_commentator.statsbomb.models import StatsBombEvent


class EventItem(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["event"] = "event"
    match_id: int
    event: StatsBombEvent


class CommentaryItem(BaseModel):
    """Commentary on the event with the same event_id. May arrive before it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["commentary"] = "commentary"
    match_id: int
    event_id: str
    commentary: Commentary


FeedItem = EventItem | CommentaryItem


def decode_event(value: bytes) -> EventItem:
    message = MatchEventMessage.model_validate_json(value)
    return EventItem(match_id=message.match_id, event=message.event)


def decode_commentary(value: bytes) -> CommentaryItem:
    message = CommentaryMessage.model_validate_json(value)
    return CommentaryItem(
        match_id=message.match_id,
        event_id=message.event_id,
        commentary=message.commentary,
    )

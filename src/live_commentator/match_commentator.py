import logging

from live_commentator.commentary import Commentator
from live_commentator.event_filter import EventFilter
from live_commentator.event_text import describe_event
from live_commentator.messages import CommentaryMessage
from live_commentator.score import ScoreTracker
from live_commentator.statsbomb.models import BaseEvent

logger = logging.getLogger(__name__)


class MatchCommentator:
    """Turns match events into commentary messages. One instance per match."""

    def __init__(self, match_id: int, commentator: Commentator) -> None:
        self._match_id = match_id
        self._commentator = commentator
        self._filter = EventFilter()
        self._tracker = ScoreTracker()

    async def handle(self, event: BaseEvent) -> CommentaryMessage | None:
        self._tracker.update(event)

        if self._filter.importance(event) is None:
            return None

        text = describe_event(event, self._tracker.score_line())
        try:
            commentary = await self._commentator.comment_on(text)
        except Exception:
            # One lost commentary must not stop the whole match
            logger.exception("Commentary failed for event %s", event.id)
            return None

        if commentary is None:
            logger.warning("No publishable commentary for event %s", event.id)
            return None

        return CommentaryMessage(
            match_id=self._match_id,
            event_id=event.id,
            commentary=commentary,
        )

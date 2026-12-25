import asyncio
from collections.abc import Callable

from live_commentator.commentary import Commentary
from live_commentator.match_commentator import MatchCommentator
from live_commentator.messages import CommentaryMessage
from live_commentator.pricing import TokenUsage
from live_commentator.statsbomb.models import BaseEvent, ShotEvent

MATCH_ID = 8658
COMMENTARY = Commentary(
    text="What a goal!",
    importance=5,
    model="test-model",
    usage=TokenUsage(input_tokens=57, output_tokens=35, thinking_tokens=0),
    cost_usd=0.0001,
)


class FakeCommentator:
    """Remembers received texts and replays prepared results, one per call."""

    def __init__(self, *results: Commentary | Exception | None) -> None:
        self._results = list(results)
        self.received: list[str] = []

    async def comment_on(
        self, event: str, max_output_tokens: int = 200
    ) -> Commentary | None:
        self.received.append(event)
        result = self._results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def handle_all(
    match_commentator: MatchCommentator, *events: BaseEvent
) -> list[CommentaryMessage | None]:
    """Feed events in order inside one event loop, like the real service does."""

    async def run() -> list[CommentaryMessage | None]:
        return [await match_commentator.handle(event) for event in events]

    return asyncio.run(run())


def test_uninteresting_event_does_not_call_llm(
    make_event: Callable[..., BaseEvent],
) -> None:
    fake = FakeCommentator()

    results = handle_all(MatchCommentator(MATCH_ID, fake), make_event("Pass"))

    assert results == [None]
    assert fake.received == []


def test_goal_becomes_message_linked_to_event(goal_shot: ShotEvent) -> None:
    fake = FakeCommentator(COMMENTARY)

    results = handle_all(MatchCommentator(MATCH_ID, fake), goal_shot)

    assert results == [
        CommentaryMessage(
            match_id=MATCH_ID, event_id=goal_shot.id, commentary=COMMENTARY
        )
    ]


def test_filtered_events_still_update_score(
    make_event: Callable[..., BaseEvent],
) -> None:
    fake = FakeCommentator(COMMENTARY)

    handle_all(
        MatchCommentator(MATCH_ID, fake),
        make_event("Pass", team="France"),
        make_event("Pass", team="Croatia"),
        make_event("Own Goal For", team="France"),
    )

    assert len(fake.received) == 1
    assert "Score: France 1 - 0 Croatia." in fake.received[0]


def test_llm_error_does_not_stop_the_match(
    make_event: Callable[..., BaseEvent],
) -> None:
    fake = FakeCommentator(RuntimeError("503"), COMMENTARY)

    first, second = handle_all(
        MatchCommentator(MATCH_ID, fake),
        make_event("Own Goal For", team="France"),
        make_event("Own Goal For", team="Croatia"),
    )

    assert first is None
    assert second is not None
    # The goal lost to the error is still counted
    assert "Score: France 1 - 1 Croatia." in fake.received[1]


def test_unpublishable_answer_is_skipped(
    make_event: Callable[..., BaseEvent],
) -> None:
    fake = FakeCommentator(None)

    results = handle_all(MatchCommentator(MATCH_ID, fake), make_event("Substitution"))

    assert results == [None]
    assert len(fake.received) == 1

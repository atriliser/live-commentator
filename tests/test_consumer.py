import asyncio
from collections.abc import AsyncIterator

from live_commentator.commentary import Commentary
from live_commentator.consumer import consume
from live_commentator.feed import (
    CommentaryItem,
    EventItem,
    FeedItem,
    decode_commentary,
    decode_event,
)
from live_commentator.messages import CommentaryMessage, MatchEventMessage
from live_commentator.pricing import TokenUsage
from live_commentator.statsbomb.models import StatsBombEvent

MATCH_ID = 8658


class FakeRecord:
    def __init__(self, value: bytes) -> None:
        self.value = value


async def fake_consumer(records: list[FakeRecord]) -> AsyncIterator[FakeRecord]:
    for record in records:
        yield record


def test_consume_puts_decoded_events_in_order(
    sample_events: list[StatsBombEvent],
) -> None:
    messages = [MatchEventMessage(match_id=MATCH_ID, event=e) for e in sample_events]
    records = [FakeRecord(m.model_dump_json().encode()) for m in messages]
    queue: asyncio.Queue[FeedItem] = asyncio.Queue()

    asyncio.run(consume(fake_consumer(records), decode_event, queue))

    received = [queue.get_nowait() for _ in range(queue.qsize())]
    assert received == [EventItem(match_id=MATCH_ID, event=e) for e in sample_events]


def test_consume_puts_decoded_commentary() -> None:
    commentary = Commentary(
        text="What a strike!",
        importance=5,
        model="fake-model",
        usage=TokenUsage(input_tokens=100, output_tokens=20, thinking_tokens=0),
        cost_usd=0.0001,
    )
    message = CommentaryMessage(
        match_id=MATCH_ID, event_id="event-1", commentary=commentary
    )
    records = [FakeRecord(message.model_dump_json().encode())]
    queue: asyncio.Queue[FeedItem] = asyncio.Queue()

    asyncio.run(consume(fake_consumer(records), decode_commentary, queue))

    assert queue.get_nowait() == CommentaryItem(
        match_id=MATCH_ID, event_id="event-1", commentary=commentary
    )
    assert queue.empty()

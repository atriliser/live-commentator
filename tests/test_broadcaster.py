import asyncio

from live_commentator.broadcaster import Broadcaster
from live_commentator.commentary import Commentary
from live_commentator.feed import CommentaryItem, EventItem, FeedItem
from live_commentator.pricing import TokenUsage
from live_commentator.statsbomb.models import StatsBombEvent

MATCH_ID = 8658


def test_run_delivers_all_messages_to_every_subscriber_in_order(
    sample_events: list[StatsBombEvent],
) -> None:
    expected: list[FeedItem] = [
        EventItem(match_id=MATCH_ID, event=e) for e in sample_events
    ]

    async def scenario() -> tuple[list[FeedItem], list[FeedItem]]:
        broadcaster = Broadcaster()
        q1 = broadcaster.subscribe()
        q2 = broadcaster.subscribe()
        source: asyncio.Queue[FeedItem] = asyncio.Queue()

        task = asyncio.create_task(broadcaster.run(source))
        for message in expected:
            source.put_nowait(message)

        received_1 = [await q1.get() for _ in range(len(expected))]
        received_2 = [await q2.get() for _ in range(len(expected))]
        task.cancel()
        return received_1, received_2

    received_1, received_2 = asyncio.run(scenario())

    assert received_1 == expected
    assert received_2 == expected


def test_run_skips_full_subscriber_and_still_delivers_to_others(
    sample_events: list[StatsBombEvent],
) -> None:
    expected: list[FeedItem] = [
        EventItem(match_id=MATCH_ID, event=e) for e in sample_events
    ]

    async def scenario() -> list[FeedItem]:
        broadcaster = Broadcaster()
        slow = broadcaster.subscribe()
        fast = broadcaster.subscribe()
        while not slow.full():
            slow.put_nowait(expected[0])
        source: asyncio.Queue[FeedItem] = asyncio.Queue()
        task = asyncio.create_task(broadcaster.run(source))
        for message in expected:
            source.put_nowait(message)
        received = [await fast.get() for _ in range(len(expected))]
        task.cancel()
        return received

    received = asyncio.run(scenario())
    assert received == expected


def test_unsubscribed_queue_receives_nothing(
    sample_events: list[StatsBombEvent],
) -> None:
    expected: list[FeedItem] = [
        EventItem(match_id=MATCH_ID, event=e) for e in sample_events
    ]

    async def scenario() -> tuple[list[FeedItem], asyncio.Queue[FeedItem]]:
        broadcaster = Broadcaster()
        kept = broadcaster.subscribe()
        gone = broadcaster.subscribe()
        broadcaster.unsubscribe(gone)
        source: asyncio.Queue[FeedItem] = asyncio.Queue()
        task = asyncio.create_task(broadcaster.run(source))
        for message in expected:
            source.put_nowait(message)
        received = [await kept.get() for _ in range(len(expected))]
        task.cancel()
        return received, gone

    received, gone = asyncio.run(scenario())
    assert received == expected
    assert gone.empty()


def test_run_survives_dropping_commentary_for_full_subscriber() -> None:
    commentary = CommentaryItem(
        match_id=MATCH_ID,
        event_id="event-1",
        commentary=Commentary(
            text="What a strike!",
            importance=5,
            model="fake-model",
            usage=TokenUsage(input_tokens=100, output_tokens=20, thinking_tokens=0),
            cost_usd=0.0001,
        ),
    )

    async def scenario() -> FeedItem:
        broadcaster = Broadcaster()
        slow = broadcaster.subscribe()
        while not slow.full():
            slow.put_nowait(commentary)
        source: asyncio.Queue[FeedItem] = asyncio.Queue()
        task = asyncio.create_task(broadcaster.run(source))
        source.put_nowait(commentary)
        await asyncio.sleep(0)
        fast = broadcaster.subscribe()
        source.put_nowait(commentary)
        received = await asyncio.wait_for(fast.get(), timeout=1)
        task.cancel()
        return received

    assert asyncio.run(scenario()) == commentary

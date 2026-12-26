import asyncio
import logging

from live_commentator.feed import FeedItem

SUBSCRIBER_QUEUE_SIZE = 100
logger = logging.getLogger(__name__)


class Broadcaster:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[FeedItem]] = set()

    def subscribe(self) -> asyncio.Queue[FeedItem]:
        feed_queue: asyncio.Queue[FeedItem] = asyncio.Queue(
            maxsize=SUBSCRIBER_QUEUE_SIZE
        )
        self._subscribers.add(feed_queue)
        return feed_queue

    def unsubscribe(self, feed_queue: asyncio.Queue[FeedItem]) -> None:
        self._subscribers.discard(feed_queue)

    async def run(self, source: asyncio.Queue[FeedItem]) -> None:
        while True:
            item = await source.get()
            for subscriber in self._subscribers:
                try:
                    subscriber.put_nowait(item)
                except asyncio.QueueFull:
                    # Only fields that every kind of item has
                    logger.warning(
                        "Subscriber queue full, dropping %s of match %s",
                        item.kind,
                        item.match_id,
                    )

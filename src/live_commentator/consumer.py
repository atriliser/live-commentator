import asyncio
from collections.abc import AsyncIterable, Callable
from typing import Protocol

from live_commentator.feed import FeedItem


class Record(Protocol):
    value: bytes


async def consume(
    consumer: AsyncIterable[Record],
    decode: Callable[[bytes], FeedItem],
    queue: asyncio.Queue[FeedItem],
) -> None:
    """Read one topic. The caller knows the topic, so it also picks the decoder."""
    async for record in consumer:
        await queue.put(decode(record.value))

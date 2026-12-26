import asyncio
import os
from collections.abc import AsyncIterable, AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from aiokafka import AIOKafkaConsumer
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.sse import EventSourceResponse

from live_commentator.broadcaster import Broadcaster
from live_commentator.consumer import consume
from live_commentator.feed import FeedItem, decode_commentary, decode_event

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
EVENTS_TOPIC = os.environ.get("KAFKA_TOPIC", "match-events")
COMMENTARY_TOPIC = os.environ.get("KAFKA_COMMENTARY_TOPIC", "match-commentary")
STATIC_DIR = Path(__file__).parent / "static"
broadcaster = Broadcaster()


@asynccontextmanager
async def lifespan(api: FastAPI) -> AsyncIterator[None]:
    events_consumer = AIOKafkaConsumer(
        EVENTS_TOPIC, bootstrap_servers=BOOTSTRAP_SERVERS, auto_offset_reset="earliest"
    )
    commentary_consumer = AIOKafkaConsumer(
        COMMENTARY_TOPIC,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        auto_offset_reset="earliest",
    )
    tasks: list[asyncio.Task[None]] = []
    try:
        await events_consumer.start()
        await commentary_consumer.start()
        # Two readers, one queue: this is where the two topics merge
        source: asyncio.Queue[FeedItem] = asyncio.Queue()
        tasks = [
            asyncio.create_task(consume(events_consumer, decode_event, source)),
            asyncio.create_task(
                consume(commentary_consumer, decode_commentary, source)
            ),
            asyncio.create_task(broadcaster.run(source)),
        ]
        yield
    finally:
        for task in tasks:
            task.cancel()
        await events_consumer.stop()
        await commentary_consumer.stop()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/matches/{match_id}/events", response_class=EventSourceResponse)
async def match_events(match_id: int) -> AsyncIterable[FeedItem]:
    feed_queue = broadcaster.subscribe()
    try:
        while True:
            yield await feed_queue.get()
    finally:
        broadcaster.unsubscribe(feed_queue)

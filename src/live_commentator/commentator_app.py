"""Service: read match events from Kafka, publish LLM commentary to Kafka."""

import asyncio
import logging
import os
from collections.abc import AsyncIterable

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from live_commentator.commentary import Commentator
from live_commentator.consumer import Record
from live_commentator.match_commentator import MatchCommentator
from live_commentator.messages import MatchEventMessage
from live_commentator.providers import build_commentator
from live_commentator.publisher import Producer

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
EVENTS_TOPIC = os.environ.get("KAFKA_TOPIC", "match-events")
COMMENTARY_TOPIC = os.environ.get("KAFKA_COMMENTARY_TOPIC", "match-commentary")
PROVIDER = os.environ.get("COMMENTATOR_PROVIDER", "openrouter")

logger = logging.getLogger(__name__)


async def run(
    consumer: AsyncIterable[Record],
    producer: Producer,
    commentator: Commentator,
    commentary_topic: str,
) -> None:
    # match_id -> its own score and filter state
    matches: dict[int, MatchCommentator] = {}

    # One event at a time: commentaries keep the order of the match
    async for record in consumer:
        message = MatchEventMessage.model_validate_json(record.value)
        match_id = message.match_id
        if match_id not in matches:
            matches[match_id] = MatchCommentator(match_id, commentator)

        result = await matches[match_id].handle(message.event)
        if result is None:
            continue

        await producer.send_and_wait(
            commentary_topic,
            key=str(match_id).encode("utf-8"),
            value=result.model_dump_json().encode("utf-8"),
        )
        logger.info(
            "Published: %s ($%.7f)", result.commentary.text, result.commentary.cost_usd
        )


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    commentator = build_commentator(PROVIDER)
    # No group and "latest": only events that arrive after the start
    consumer = AIOKafkaConsumer(
        EVENTS_TOPIC, bootstrap_servers=BOOTSTRAP_SERVERS, auto_offset_reset="latest"
    )
    producer = AIOKafkaProducer(bootstrap_servers=BOOTSTRAP_SERVERS)

    try:
        await consumer.start()
        await producer.start()
        logger.info("Commentator is ready, provider: %s", PROVIDER)
        await run(consumer, producer, commentator, COMMENTARY_TOPIC)
    finally:
        await consumer.stop()
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(main())

"""Run every key event of the match through the ADK pipeline, without Kafka."""

import asyncio
import logging
import statistics
import time

from live_commentator.cache_benchmark import EVENTS_PATH, key_event_texts
from live_commentator.providers import build_commentator


async def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    # Show every rewrite, but not the INFO logs of the libraries
    logging.getLogger("live_commentator").setLevel(logging.INFO)

    commentator = build_commentator("adk")
    texts = key_event_texts(EVENTS_PATH)
    seconds = []
    published = 0
    cost = 0.0

    for number, text in enumerate(texts, start=1):
        print(f"{number}. {text}")
        start = time.perf_counter()
        result = await commentator.comment_on(text)
        seconds.append(time.perf_counter() - start)
        if result is None:
            print("   -> dropped")
            continue
        published += 1
        cost += result.cost_usd
        print(f"   -> {result.text} [{result.importance}]")

    print()
    print(f"published: {published}/{len(texts)}")
    print(f"p50: {statistics.median(seconds):.2f} s, max: {max(seconds):.2f} s")
    print(f"cost of published commentaries: ${cost:.5f}")


if __name__ == "__main__":
    asyncio.run(main())

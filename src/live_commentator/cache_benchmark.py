"""Compare cost and latency with and without prompt caching on a real match.

Runs every key event of the match through the LLM twice: no Kafka, no pauses.
"""

import asyncio
import statistics
import time
from dataclasses import dataclass, replace
from pathlib import Path

from openai import OpenAIError

from live_commentator.commentary import Commentary, Commentator
from live_commentator.event_filter import EventFilter
from live_commentator.event_text import describe_event
from live_commentator.openrouter import (
    OpenRouterCommentator,
    create_async_openrouter_client,
    load_openrouter_settings,
)
from live_commentator.score import ScoreTracker
from live_commentator.statsbomb.loader import load_events

EVENTS_PATH = Path("data/raw/8658.json")
NO_CACHE = "no cache"
WITH_CACHE = "with cache"


@dataclass(frozen=True)
class Run:
    seconds: float
    result: Commentary


def key_event_texts(path: Path) -> list[str]:
    event_filter = EventFilter()
    tracker = ScoreTracker()
    texts = []
    for event in load_events(path):
        tracker.update(event)
        if event_filter.importance(event) is not None:
            texts.append(describe_event(event, tracker))
    return texts


async def measure(commentator: Commentator, text: str) -> Run | None:
    start = time.perf_counter()
    try:
        result = await commentator.comment_on(text)
    except OpenAIError as error:
        print(f"  failed: {error}")
        return None
    seconds = time.perf_counter() - start
    return Run(seconds, result) if result is not None else None


def summary_row(name: str, runs: list[Run]) -> str:
    seconds = [run.seconds for run in runs]
    usages = [run.result.usage for run in runs]
    p95 = statistics.quantiles(seconds, n=20, method="inclusive")[18]
    cost = sum(run.result.cost_usd for run in runs)
    input_tokens = sum(usage.input_tokens for usage in usages)
    cached = sum(usage.cached_tokens for usage in usages)
    hits = sum(usage.cached_tokens > 0 for usage in usages)
    return (
        f"| {name} | {len(runs)} | {input_tokens / len(runs):.0f} "
        f"| {cached / input_tokens:.0%} | {hits} "
        f"| ${cost / len(runs):.7f} | ${cost:.5f} "
        f"| {statistics.median(seconds):.2f} s | {p95:.2f} s |"
    )


async def main() -> None:
    client = create_async_openrouter_client()
    settings = load_openrouter_settings()
    commentators = {
        NO_CACHE: OpenRouterCommentator(client, replace(settings, cache_prompt=False)),
        WITH_CACHE: OpenRouterCommentator(client, replace(settings, cache_prompt=True)),
    }
    runs: dict[str, list[Run]] = {name: [] for name in commentators}

    for number, text in enumerate(key_event_texts(EVENTS_PATH), start=1):
        print(f"{number}. {text}")
        # Alternate the order, so that neither variant is always the first
        names = list(commentators) if number % 2 else list(reversed(commentators))
        for name in names:
            run = await measure(commentators[name], text)
            if run is None:
                continue
            runs[name].append(run)
            usage = run.result.usage
            print(
                f"  {name}: {run.result.text} [{run.result.importance}] "
                f"cached {usage.cached_tokens}, written {usage.cache_write_tokens}"
            )

    print()
    print(
        "| Variant | Calls | Avg input tokens | Cached input | Cache hits "
        "| Avg cost | Match cost | p50 | p95 |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, variant_runs in runs.items():
        if len(variant_runs) >= 2:
            print(summary_row(name, variant_runs))


if __name__ == "__main__":
    asyncio.run(main())

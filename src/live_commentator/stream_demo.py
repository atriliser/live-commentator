"""Measure streaming latency (TTFT and total) for short and long answers.

Usage:
    uv run --env-file .env python -m live_commentator.stream_demo short
    uv run --env-file .env python -m live_commentator.stream_demo long
"""

import statistics
import sys
import time
from dataclasses import dataclass

from google import genai
from google.genai import types

from live_commentator.gemini import load_gemini_settings, read_usage

RUNS = 10
PAUSE_SECONDS = 1.0


@dataclass(frozen=True)
class Scenario:
    system_instruction: str
    contents: str
    max_output_tokens: int


@dataclass(frozen=True)
class Timing:
    ttft: float
    total: float
    output_tokens: int


SCENARIOS = {
    "short": Scenario(
        system_instruction=(
            "You are a live football commentator. "
            "Write one short, energetic sentence about the match event."
        ),
        contents=(
            "Minute 65. Kylian Mbappe (France) scores from 25 meters. "
            "France 4 - 1 Croatia."
        ),
        max_output_tokens=200,
    ),
    "long": Scenario(
        system_instruction=(
            "You are a football analyst. Write a pre-match preview of about "
            "300 words: form, key players, tactics and a prediction. "
            "Plain text, no headings."
        ),
        contents=(
            "2018 FIFA World Cup final, 15 July 2018, Luzhniki Stadium, Moscow. "
            "France vs Croatia."
        ),
        max_output_tokens=1000,
    ),
}


def measure_once(
    client: genai.Client,
    model: str,
    scenario: Scenario,
    config: types.GenerateContentConfig,
) -> Timing:
    start = time.perf_counter()
    ttft: float | None = None
    output_tokens = 0
    for chunk in client.models.generate_content_stream(
        model=model, contents=scenario.contents, config=config
    ):
        if ttft is None and chunk.text:
            ttft = time.perf_counter() - start
        if chunk.usage_metadata is not None:
            output_tokens = read_usage(chunk.usage_metadata).output_tokens
    total = time.perf_counter() - start
    return Timing(
        ttft=ttft if ttft is not None else total,
        total=total,
        output_tokens=output_tokens,
    )


def p95(values: list[float]) -> float:
    return statistics.quantiles(values, n=20, method="inclusive")[18]


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "short"
    if name not in SCENARIOS:
        sys.exit(f"unknown scenario {name!r}, expected one of: {', '.join(SCENARIOS)}")
    scenario = SCENARIOS[name]

    settings = load_gemini_settings()
    client = genai.Client()
    config = types.GenerateContentConfig(
        system_instruction=scenario.system_instruction,
        max_output_tokens=scenario.max_output_tokens,
        thinking_config=types.ThinkingConfig(
            thinking_level=types.ThinkingLevel.MINIMAL
        ),
    )

    timings: list[Timing] = []
    for run in range(1, RUNS + 1):
        timing = measure_once(client, settings.model, scenario, config)
        print(
            f"run {run:2}: ttft={timing.ttft:.2f}s total={timing.total:.2f}s "
            f"output_tokens={timing.output_tokens}"
        )
        timings.append(timing)
        time.sleep(PAUSE_SECONDS)

    ttfts = [t.ttft for t in timings]
    totals = [t.total for t in timings]
    tokens = [t.output_tokens for t in timings]
    print(f"scenario: {name}")
    print(f"TTFT   p50={statistics.median(ttfts):.2f}s  p95={p95(ttfts):.2f}s")
    print(f"total  p50={statistics.median(totals):.2f}s  p95={p95(totals):.2f}s")
    print(f"output tokens p50={statistics.median(tokens):.0f}")


if __name__ == "__main__":
    main()

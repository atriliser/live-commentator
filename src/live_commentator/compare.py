import asyncio
import statistics
import time
from dataclasses import dataclass

from google import genai

from live_commentator.commentary import Commentary, Commentator
from live_commentator.gemini import GeminiCommentator, load_gemini_settings
from live_commentator.openrouter import (
    OpenRouterCommentator,
    OpenRouterSettings,
    create_async_openrouter_client,
)
from live_commentator.pricing import ModelPrice

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."
RUNS = 5
PAUSE_SECONDS = 1.0

# One-off experiment: prices from https://openrouter.ai/api/v1/models (2026-12-06).
OPENROUTER_MODELS = (
    OpenRouterSettings("anthropic/claude-haiku-5.5", ModelPrice(0.10, 0.50)),
    OpenRouterSettings("meta-llama/llama-3.1-8b-instruct", ModelPrice(0.05, 0.08)),
)


@dataclass(frozen=True)
class Run:
    seconds: float
    result: Commentary | None


def build_candidates() -> list[tuple[str, Commentator]]:
    gemini_settings = load_gemini_settings()
    candidates: list[tuple[str, Commentator]] = [
        (gemini_settings.model, GeminiCommentator(genai.Client(), gemini_settings))
    ]
    client = create_async_openrouter_client()
    for settings in OPENROUTER_MODELS:
        candidates.append((settings.model, OpenRouterCommentator(client, settings)))
    return candidates


async def measure(commentator: Commentator) -> Run:
    start = time.perf_counter()
    result = await commentator.comment_on(EVENT)
    return Run(seconds=time.perf_counter() - start, result=result)


def print_summary(name: str, runs: list[Run]) -> None:
    ok = [run.result for run in runs if run.result is not None]
    seconds = [run.seconds for run in runs]
    if not ok:
        print(f"{name:35} ok 0/{len(runs)}")
        return
    input_tokens = statistics.mean(c.usage.input_tokens for c in ok)
    output_tokens = statistics.mean(c.usage.output_tokens for c in ok)
    cost = statistics.mean(c.cost_usd for c in ok)
    importance = [c.importance for c in ok]
    print(
        f"{name:35} ok {len(ok)}/{len(runs)}"
        f"  p50 {statistics.median(seconds):.2f}s  max {max(seconds):.2f}s"
        f"  in {input_tokens:.0f}  out {output_tokens:.0f}"
        f"  ${cost:.7f}  importance {importance}"
    )


async def main() -> None:
    candidates = build_candidates()
    runs: dict[str, list[Run]] = {name: [] for name, _ in candidates}

    for run_number in range(1, RUNS + 1):
        for name, commentator in candidates:
            run = await measure(commentator)
            runs[name].append(run)
            text = run.result.text if run.result is not None else None
            print(f"run {run_number} {name}: {run.seconds:.2f}s {text!r}")
            await asyncio.sleep(PAUSE_SECONDS)

    print()
    for name, model_runs in runs.items():
        print_summary(name, model_runs)


if __name__ == "__main__":
    asyncio.run(main())

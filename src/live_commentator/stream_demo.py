import statistics
import time

from google import genai
from google.genai import types

from live_commentator.gemini import SYSTEM_INSTRUCTION, load_gemini_settings

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."
RUNS = 10


def measure_once(
    client: genai.Client, model: str, config: types.GenerateContentConfig
) -> tuple[float, float]:
    start = time.perf_counter()
    ttft: float | None = None
    for chunk in client.models.generate_content_stream(
        model=model, contents=EVENT, config=config
    ):
        if ttft is None and chunk.text:
            ttft = time.perf_counter() - start
    total = time.perf_counter() - start
    # Текста не было совсем — первым «результатом» считаем конец ответа
    return (ttft if ttft is not None else total), total


def p95(values: list[float]) -> float:
    return statistics.quantiles(values, n=20)[18]


def main() -> None:
    settings = load_gemini_settings()
    client = genai.Client()
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        max_output_tokens=200,
        thinking_config=types.ThinkingConfig(
            thinking_level=types.ThinkingLevel.MINIMAL
        ),
    )

    ttfts: list[float] = []
    totals: list[float] = []
    for run in range(1, RUNS + 1):
        ttft, total = measure_once(client, settings.model, config)
        ttfts.append(ttft)
        totals.append(total)
        print(f"run {run}: ttft={ttft:.2f}s total={total:.2f}s")
        time.sleep(1)

    print(f"TTFT  p50={statistics.median(ttfts):.2f}s  p95={p95(ttfts):.2f}s")
    print(f"total p50={statistics.median(totals):.2f}s  p95={p95(totals):.2f}s")


if __name__ == "__main__":
    main()

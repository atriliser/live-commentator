import asyncio
import sys

from live_commentator.providers import build_commentator

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."


async def main() -> None:
    provider = sys.argv[1] if len(sys.argv) > 1 else "gemini"
    commentator = build_commentator(provider)
    for limit in (200, 5):
        result = await commentator.comment_on(EVENT, max_output_tokens=limit)
        print(f"max_output_tokens={limit}:", result)


if __name__ == "__main__":
    asyncio.run(main())

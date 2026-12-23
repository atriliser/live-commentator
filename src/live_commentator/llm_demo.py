import asyncio
import sys

from google import genai

from live_commentator.commentary import Commentator
from live_commentator.gemini import GeminiCommentator, load_gemini_settings
from live_commentator.openrouter import (
    OpenRouterCommentator,
    create_async_openrouter_client,
    load_openrouter_settings,
)

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."


def build_commentator(provider: str) -> Commentator:
    match provider:
        case "gemini":
            return GeminiCommentator(genai.Client(), load_gemini_settings())
        case "openrouter":
            return OpenRouterCommentator(
                create_async_openrouter_client(), load_openrouter_settings()
            )
        case _:
            sys.exit(f"Unknown provider: {provider}. Use 'gemini' or 'openrouter'.")


async def main() -> None:
    provider = sys.argv[1] if len(sys.argv) > 1 else "gemini"
    commentator = build_commentator(provider)
    for limit in (200, 5):
        result = await commentator.comment_on(EVENT, max_output_tokens=limit)
        print(f"max_output_tokens={limit}:", result)


if __name__ == "__main__":
    asyncio.run(main())

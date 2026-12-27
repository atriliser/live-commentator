"""Build a Commentator by provider name."""

from google import genai

from live_commentator.adk_commentator import AdkCommentator
from live_commentator.commentary import Commentator
from live_commentator.gemini import GeminiCommentator, load_gemini_settings
from live_commentator.openrouter import (
    OpenRouterCommentator,
    create_async_openrouter_client,
    load_openrouter_settings,
)


def build_commentator(provider: str) -> Commentator:
    match provider:
        case "gemini":
            return GeminiCommentator(genai.Client(), load_gemini_settings())
        case "openrouter":
            return OpenRouterCommentator(
                create_async_openrouter_client(), load_openrouter_settings()
            )
        case "adk":
            return AdkCommentator(load_openrouter_settings())
        case _:
            raise ValueError(
                f"Unknown provider: {provider}. Use 'gemini', 'openrouter' or 'adk'."
            )

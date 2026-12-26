from openai.types import CompletionUsage
from openai.types.completion_usage import PromptTokensDetails

from live_commentator.openrouter import build_system_message, read_usage
from live_commentator.pricing import TokenUsage


def test_system_message_without_cache_is_plain_text() -> None:
    assert build_system_message("Rules", cache_prompt=False) == {
        "role": "system",
        "content": "Rules",
    }


def test_system_message_with_cache_marks_the_prompt() -> None:
    assert build_system_message("Rules", cache_prompt=True) == {
        "role": "system",
        "content": [
            {
                "type": "text",
                "text": "Rules",
                "cache_control": {"type": "ephemeral"},
            }
        ],
    }


def test_read_usage_keeps_cache_counters() -> None:
    usage = CompletionUsage(
        prompt_tokens=1200,
        completion_tokens=50,
        total_tokens=1250,
        prompt_tokens_details=PromptTokensDetails(
            cached_tokens=900, cache_write_tokens=20
        ),
    )

    assert read_usage(usage) == TokenUsage(
        1200, 50, 0, cached_tokens=900, cache_write_tokens=20
    )

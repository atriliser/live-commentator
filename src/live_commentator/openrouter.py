from openai.types import CompletionUsage

from live_commentator.pricing import TokenUsage


def read_usage(usage: CompletionUsage | None) -> TokenUsage:
    if usage is None:
        return TokenUsage(0, 0, 0)

    details = usage.completion_tokens_details
    reasoning_tokens = (
        details.reasoning_tokens
        if details is not None and details.reasoning_tokens is not None
        else 0
    )

    return TokenUsage(
        input_tokens=usage.prompt_tokens,
        output_tokens=usage.completion_tokens - reasoning_tokens,
        thinking_tokens=reasoning_tokens,
    )

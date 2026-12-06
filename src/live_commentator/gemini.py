import os
from dataclasses import dataclass

from google import genai
from google.genai import types

from live_commentator.commentary import Commentary, CommentaryDraft, parse_draft
from live_commentator.pricing import ModelPrice, TokenUsage, cost_usd

SYSTEM_INSTRUCTION = (
    "You are a live football commentator. "
    "Comment on the match event and rate its importance. "
    "Write exactly one sentence, at most 25 words."
)
RESPONSE_SCHEMA = CommentaryDraft.model_json_schema()


@dataclass(frozen=True)
class GeminiSettings:
    model: str
    price: ModelPrice


def load_gemini_settings() -> GeminiSettings:
    return GeminiSettings(
        model=os.environ["GEMINI_MODEL"],
        price=ModelPrice(
            input_per_million=float(os.environ["GEMINI_INPUT_PRICE_PER_MILLION"]),
            output_per_million=float(os.environ["GEMINI_OUTPUT_PRICE_PER_MILLION"]),
        ),
    )


def is_publishable(finish_reason: types.FinishReason | None) -> bool:
    return finish_reason == types.FinishReason.STOP


def read_usage(usage: types.GenerateContentResponseUsageMetadata | None) -> TokenUsage:
    if usage is None:
        return TokenUsage(0, 0, 0)

    input_tokens = (
        usage.prompt_token_count if usage.prompt_token_count is not None else 0
    )
    output_tokens = (
        usage.candidates_token_count if usage.candidates_token_count is not None else 0
    )
    thinking_tokens = (
        usage.thoughts_token_count if usage.thoughts_token_count is not None else 0
    )

    return TokenUsage(input_tokens, output_tokens, thinking_tokens)


class GeminiCommentator:
    def __init__(self, client: genai.Client, settings: GeminiSettings) -> None:
        self._client = client
        self._settings = settings

    def comment_on(self, event: str, max_output_tokens: int = 200) -> Commentary | None:
        response = self._client.models.generate_content(
            model=self._settings.model,
            contents=event,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=max_output_tokens,
                thinking_config=types.ThinkingConfig(
                    thinking_level=types.ThinkingLevel.MINIMAL
                ),
                response_mime_type="application/json",
                response_json_schema=RESPONSE_SCHEMA,
            ),
        )

        finish_reason = (
            response.candidates[0].finish_reason if response.candidates else None
        )
        if not is_publishable(finish_reason):
            return None

        draft = parse_draft(response.text)
        if draft is None:
            return None

        usage = read_usage(response.usage_metadata)
        return Commentary(
            text=draft.text,
            importance=draft.importance,
            model=self._settings.model,
            usage=usage,
            cost_usd=cost_usd(
                usage.input_tokens,
                usage.output_tokens,
                usage.thinking_tokens,
                self._settings.price,
            ),
        )

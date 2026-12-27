"""Commentator built as a Google ADK agent. Same interface as OpenRouterCommentator."""

import logging
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm, LiteLLMClient
from google.adk.runners import InMemoryRunner
from google.genai import types

from live_commentator.commentary import (
    SYSTEM_INSTRUCTION,
    Commentary,
    CommentaryDraft,
    parse_draft,
)
from live_commentator.openrouter import (
    SESSION_ID,
    OpenRouterSettings,
    read_usage,
)
from live_commentator.pricing import cost_usd

APP_NAME = "live-commentator"
USER_ID = "commentator-service"

logger = logging.getLogger(__name__)


class RecordingClient(LiteLLMClient):
    """Keeps the raw response: ADK events have token counts, but not the price."""

    def __init__(self) -> None:
        super().__init__()
        self.last_response: Any = None

    async def acompletion(self, *args: Any, **kwargs: Any) -> Any:
        self.last_response = await super().acompletion(*args, **kwargs)
        return self.last_response


def build_generation_agent(
    settings: OpenRouterSettings, client: LiteLLMClient, max_output_tokens: int
) -> LlmAgent:
    options: dict[str, Any] = {
        "extra_body": {
            "session_id": SESSION_ID,
            # Haiku 5.5 thinks by default: slower, and it spends max_output_tokens
            "reasoning": {"enabled": False},
        }
    }
    if settings.cache_prompt:
        # The bookmark: LiteLLM puts cache_control on the system message
        options["cache_control_injection_points"] = [
            {"location": "message", "role": "system"}
        ]

    return LlmAgent(
        name="generation",
        description="Writes one sentence of live commentary about a match event.",
        # "openrouter/" tells LiteLLM where to send the request
        model=LiteLlm(
            model=f"openrouter/{settings.model}", llm_client=client, **options
        ),
        instruction=SYSTEM_INSTRUCTION,
        output_schema=CommentaryDraft,
        generate_content_config=types.GenerateContentConfig(
            max_output_tokens=max_output_tokens
        ),
    )


class AdkCommentator:
    def __init__(self, settings: OpenRouterSettings) -> None:
        self._settings = settings

    async def comment_on(
        self, event: str, max_output_tokens: int = 200
    ) -> Commentary | None:
        client = RecordingClient()
        agent = build_generation_agent(self._settings, client, max_output_tokens)
        # A new runner and session per event: the agent must not see earlier events
        runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
        session = await runner.session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID
        )

        raw: str | None = None
        async for step in runner.run_async(
            user_id=USER_ID,
            session_id=session.id,
            new_message=types.UserContent(event),
        ):
            if step.is_final_response() and step.content and step.content.parts:
                # A thought is a separate part, it must not be mixed with the answer
                raw = "".join(
                    part.text or "" for part in step.content.parts if not part.thought
                )

        response = client.last_response
        # A truncated answer is broken JSON, so parse_draft rejects it
        draft = parse_draft(raw)
        if draft is None or response is None:
            reason = response.choices[0].finish_reason if response else "no response"
            logger.warning("Answer rejected, finish_reason=%s: %r", reason, raw)
            return None

        usage = read_usage(response.usage)
        # Actual charge from OpenRouter, the estimate is only a fallback
        cost = getattr(response.usage, "cost", None)
        if cost is None:
            cost = cost_usd(
                usage.input_tokens,
                usage.output_tokens,
                usage.thinking_tokens,
                self._settings.price,
            )
        return Commentary(
            text=draft.text,
            importance=draft.importance,
            model=self._settings.model,
            usage=usage,
            cost_usd=float(cost),
        )

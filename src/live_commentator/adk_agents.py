"""LLM agents of the commentary pipeline: what each one is told and must return."""

import re
from typing import Any, Literal

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm, LiteLLMClient
from google.genai import types
from pydantic import BaseModel, Field

from live_commentator.commentary import SYSTEM_INSTRUCTION, CommentaryDraft
from live_commentator.openrouter import SESSION_ID, OpenRouterSettings
from live_commentator.prompts import load_prompt

CRITIQUE_INSTRUCTION = load_prompt("critique_v2")
CRITIQUE_MAX_TOKENS = 600
# The event never says which team plays at home, so these words are always invented
HOME_AWAY = re.compile(
    r"\b(hosts?|home (?:side|team)|visitors|away (?:side|team))\b", re.IGNORECASE
)


class CheckedDetail(BaseModel):
    # The order matters: the model writes the reason first, then the verdict
    quote: str = Field(description="Exact words from the sentence.")
    reason: str = Field(description="Comparison of the quote with the event.")
    verdict: Literal["supported", "invented"]


class Critique(BaseModel):
    details: list[CheckedDetail] = Field(description="Factual details, may be empty.")


def find_problems(critique: Critique, sentence: str) -> list[str]:
    """Problems found by the model plus those that plain code can find."""
    problems = [
        f"'{detail.quote}': {detail.reason}"
        for detail in critique.details
        if detail.verdict == "invented"
    ]
    problems += [
        f"'{match.group()}': the event does not say which team plays at home."
        for match in HOME_AWAY.finditer(sentence)
    ]
    return problems


class RecordingClient(LiteLLMClient):
    """Keeps raw responses: ADK events have token counts, but not the price."""

    def __init__(self) -> None:
        super().__init__()
        self.responses: list[Any] = []

    async def acompletion(self, *args: Any, **kwargs: Any) -> Any:
        response = await super().acompletion(*args, **kwargs)
        self.responses.append(response)
        return response


def build_model(settings: OpenRouterSettings, client: LiteLLMClient) -> LiteLlm:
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
    # "openrouter/" tells LiteLLM where to send the request
    return LiteLlm(model=f"openrouter/{settings.model}", llm_client=client, **options)


def build_generation_agent(
    settings: OpenRouterSettings, client: LiteLLMClient, max_output_tokens: int
) -> LlmAgent:
    return LlmAgent(
        name="generation",
        description="Writes one sentence of live commentary about a match event.",
        model=build_model(settings, client),
        instruction=SYSTEM_INSTRUCTION,
        output_schema=CommentaryDraft,
        # Each call gets everything it needs in its input, not from the history
        include_contents="none",
        generate_content_config=types.GenerateContentConfig(
            max_output_tokens=max_output_tokens
        ),
    )


def build_critique_agent(
    settings: OpenRouterSettings, client: LiteLLMClient
) -> LlmAgent:
    return LlmAgent(
        name="critique",
        description="Finds invented details in a sentence of commentary.",
        model=build_model(settings, client),
        instruction=CRITIQUE_INSTRUCTION,
        output_schema=Critique,
        include_contents="none",
        generate_content_config=types.GenerateContentConfig(
            max_output_tokens=CRITIQUE_MAX_TOKENS
        ),
    )

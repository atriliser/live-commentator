"""Commentary pipeline as a Google ADK graph: generation -> critique -> rewrite."""

import logging
from typing import Any

from google.adk.agents import Context
from google.adk.runners import InMemoryRunner
from google.adk.workflow import START, Workflow
from google.genai import types
from pydantic import ValidationError

from live_commentator.adk_agents import (
    Critique,
    RecordingClient,
    build_critique_agent,
    build_generation_agent,
    find_problems,
)
from live_commentator.commentary import Commentary, CommentaryDraft
from live_commentator.openrouter import OpenRouterSettings, read_usage
from live_commentator.pricing import ModelPrice, TokenUsage, cost_usd

APP_NAME = "live-commentator"
USER_ID = "commentator-service"
MAX_REWRITES = 1

logger = logging.getLogger(__name__)


def critique_input(event: str, sentence: str) -> str:
    return f"Event: {event}\nSentence: {sentence}"


def rewrite_input(event: str, sentence: str, problems: list[str]) -> str:
    problem_lines = "\n".join(f"- {problem}" for problem in problems)
    return (
        f"{event}\n\n"
        f"Your previous sentence was rejected: {sentence}\n"
        f"Problems:\n{problem_lines}\n"
        "Write a new sentence about the same event without these problems."
    )


def build_workflow(
    settings: OpenRouterSettings,
    client: RecordingClient,
    event: str,
    max_output_tokens: int,
) -> Workflow:
    generation = build_generation_agent(settings, client, max_output_tokens)
    critique = build_critique_agent(settings, client)

    # Plain functions are graph nodes too. node_input is the previous node's output,
    # ctx.state is a dictionary shared by all nodes of one run.
    def ask_critique(ctx: Context, node_input: dict[str, Any]) -> str:
        ctx.state["draft"] = node_input
        return critique_input(event, node_input["text"])

    def decide(ctx: Context, node_input: dict[str, Any]) -> str:
        sentence: str = ctx.state["draft"]["text"]
        problems = find_problems(Critique.model_validate(node_input), sentence)
        rewrites = ctx.state.get("rewrites", 0)

        if not problems:
            ctx.route = "publish"
            return sentence
        if rewrites >= MAX_REWRITES:
            logger.warning("Rejected after rewrite: %s %s", sentence, problems)
            ctx.route = "use_event_text"
            return sentence

        logger.info("Rewrite: %s %s", sentence, problems)
        ctx.state["rewrites"] = rewrites + 1
        ctx.route = "rewrite"
        return rewrite_input(event, sentence, problems)

    def publish(ctx: Context) -> None:
        ctx.state["approved"] = ctx.state["draft"]

    def use_event_text(ctx: Context) -> None:
        # Plain, but true: a goal must never disappear from the feed
        ctx.state["approved"] = {**ctx.state["draft"], "text": event}

    return Workflow(
        name="commentary",
        edges=[
            (START, generation, ask_critique, critique, decide),
            (
                decide,
                {
                    "publish": publish,
                    "rewrite": generation,
                    "use_event_text": use_event_text,
                },
            ),
        ],
    )


def total_usage(responses: list[Any]) -> TokenUsage:
    usages = [read_usage(response.usage) for response in responses]
    return TokenUsage(
        input_tokens=sum(usage.input_tokens for usage in usages),
        output_tokens=sum(usage.output_tokens for usage in usages),
        thinking_tokens=sum(usage.thinking_tokens for usage in usages),
        cached_tokens=sum(usage.cached_tokens for usage in usages),
        cache_write_tokens=sum(usage.cache_write_tokens for usage in usages),
    )


def call_cost(response: Any, price: ModelPrice) -> float:
    # Actual charge from OpenRouter, the estimate is only a fallback
    cost = getattr(response.usage, "cost", None)
    if cost is not None:
        return float(cost)
    usage = read_usage(response.usage)
    return cost_usd(
        usage.input_tokens, usage.output_tokens, usage.thinking_tokens, price
    )


class AdkCommentator:
    def __init__(self, settings: OpenRouterSettings) -> None:
        self._settings = settings

    async def comment_on(
        self, event: str, max_output_tokens: int = 200
    ) -> Commentary | None:
        client = RecordingClient()
        workflow = build_workflow(self._settings, client, event, max_output_tokens)
        # A new session per event: its state must not leak into the next event
        runner = InMemoryRunner(node=workflow, app_name=APP_NAME)
        session = await runner.session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID
        )

        try:
            async for _ in runner.run_async(
                user_id=USER_ID,
                session_id=session.id,
                new_message=types.UserContent(event),
            ):
                pass
        except ValidationError as error:
            # An agent returned broken JSON, for example a truncated one
            logger.warning("Agent answer does not match its schema: %s", error)
            return None

        finished = await runner.session_service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session.id
        )
        approved = finished.state.get("approved") if finished is not None else None
        if approved is None:
            return None

        draft = CommentaryDraft.model_validate(approved)
        # Usage and cost of the whole pipeline, not only of the last call
        return Commentary(
            text=draft.text,
            importance=draft.importance,
            model=self._settings.model,
            usage=total_usage(client.responses),
            cost_usd=sum(
                call_cost(response, self._settings.price)
                for response in client.responses
            ),
        )

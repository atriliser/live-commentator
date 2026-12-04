from collections.abc import Callable
from typing import Any

from google.genai import types
from pydantic import BaseModel, ConfigDict, Field, ValidationError

GET_PLAYER_STATS_NAME = "get_player_stats"

# Голы в финале ЧМ-2018 к 65-й минуте, включая гол Мбаппе.
# Пока захардкожено; настоящий подсчёт по событиям — Модуль 4.
PLAYER_GOALS = {
    "Kylian Mbappe": 1,
    "Paul Pogba": 1,
    "Antoine Griezmann": 1,
    "Ivan Perisic": 1,
}


class PlayerStatsArgs(BaseModel):
    model_config = ConfigDict(frozen=True)

    player_name: str = Field(
        min_length=1,
        description="Full player name exactly as in the match event, e.g. 'Kylian Mbappe'.",
    )


GET_PLAYER_STATS = types.FunctionDeclaration(
    name=GET_PLAYER_STATS_NAME,
    description=(
        "Returns the player's statistics in this match so far, including the latest "
        "event. Use it when the player's earlier contribution makes the comment better."
    ),
    parameters_json_schema=PlayerStatsArgs.model_json_schema(),
)

TOOL_DECLARATIONS = [GET_PLAYER_STATS]


def get_player_stats(args: dict[str, Any]) -> dict[str, Any]:
    parsed = PlayerStatsArgs.model_validate(args)
    goals = PLAYER_GOALS.get(parsed.player_name)
    if goals is None:
        return {"error": f"No stats for player: {parsed.player_name}"}
    return {"player_name": parsed.player_name, "goals": goals}


TOOLS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    GET_PLAYER_STATS_NAME: get_player_stats,
}


def run_tool_call(call: types.FunctionCall) -> types.Part:
    name = call.name
    tool = TOOLS.get(name) if name is not None else None
    if name is None or tool is None:
        return types.Part.from_function_response(
            name=name or "unknown",
            response={"error": f"Unknown tool: {name}"},
        )

    try:
        result = tool(call.args or {})
    except ValidationError as error:
        return types.Part.from_function_response(
            name=name, response={"error": str(error)}
        )

    return types.Part.from_function_response(name=name, response={"result": result})

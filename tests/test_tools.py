from google.genai import types

from live_commentator.tools import run_tool_call


def test_run_tool_call_positive() -> None:
    call = types.FunctionCall(
        name="get_player_stats", args={"player_name": "Kylian Mbappe"}
    )

    part = run_tool_call(call)
    assert part.function_response is not None
    assert part.function_response.response == {
        "result": {"player_name": "Kylian Mbappe", "goals_before_this_event": 0}
    }


def test_run_tool_call_not_existing_func() -> None:
    call = types.FunctionCall(name="get_weather", args={})

    part = run_tool_call(call)
    assert part.function_response is not None
    assert part.function_response.response is not None
    assert "error" in part.function_response.response


def test_run_tool_call_with_no_args() -> None:
    call = types.FunctionCall(name="get_player_stats", args={})

    part = run_tool_call(call)
    assert part.function_response is not None
    assert part.function_response.response is not None
    assert "error" in part.function_response.response

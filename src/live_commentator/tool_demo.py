import time

from google import genai
from google.genai import types

from live_commentator.gemini import load_gemini_settings
from live_commentator.tools import TOOL_DECLARATIONS, run_tool_call

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."

SYSTEM_INSTRUCTION = (
    "You are a live football commentator. "
    "Write one short, energetic sentence about the match event. "
    "Use the tools when a player's earlier contribution in this match "
    "makes the comment better."
)

MAX_STEPS = 3


def print_response(label: str, response: types.GenerateContentResponse) -> None:
    candidate = response.candidates[0] if response.candidates else None
    print(f"--- {label} ---")
    print("function_calls:", response.function_calls)
    print("finish_reason:", candidate.finish_reason if candidate else None)
    print("text:", repr(response.text))
    print("usage:", response.usage_metadata)


def main() -> None:
    settings = load_gemini_settings()
    client = genai.Client()
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        max_output_tokens=200,
        thinking_config=types.ThinkingConfig(
            thinking_level=types.ThinkingLevel.MINIMAL
        ),
        tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
    )

    contents: list[types.ContentUnion] = [
        types.Content(role="user", parts=[types.Part(text=EVENT)]),
    ]

    start_loop = time.perf_counter()

    for step in range(1, MAX_STEPS + 1):
        start = time.perf_counter()
        response = client.models.generate_content(
            model=settings.model, contents=contents, config=config
        )
        print(f"request {step} took: {time.perf_counter() - start:.2f}s")
        print_response(f"request {step}", response)

        calls = response.function_calls
        if not calls:
            print(f"Total: {time.perf_counter() - start_loop:.2f}s")
            return

        model_turn = response.candidates[0].content if response.candidates else None
        if model_turn is None:
            print("model asked for a tool but returned no content")
            return
        contents.append(model_turn)

        parts = [run_tool_call(call) for call in calls]
        for call, part in zip(calls, parts, strict=True):
            result = part.function_response.response if part.function_response else None
            print(f"tool call: {call.name}({call.args}) -> {result}")
        contents.append(types.Content(role="user", parts=parts))

    print(f"stopped: model still asks for tools after {MAX_STEPS} requests")


if __name__ == "__main__":
    main()

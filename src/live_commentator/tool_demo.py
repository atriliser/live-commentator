from google import genai
from google.genai import types

from live_commentator.gemini import load_gemini_settings

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters."

SYSTEM_INSTRUCTION = (
    "You are a live football commentator. "
    "Write one short, energetic sentence about the match event. "
    "Always mention the current score."
)

GET_SCORE_NAME = "get_score"

GET_SCORE = types.FunctionDeclaration(
    name=GET_SCORE_NAME,
    description="Returns the current score of the match, including the latest event.",
)


def get_score() -> dict[str, int]:
    return {"France": 4, "Croatia": 1}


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
        tools=[types.Tool(function_declarations=[GET_SCORE])],
    )

    contents: list[types.ContentUnion] = [
        types.Content(role="user", parts=[types.Part(text=EVENT)]),
    ]

    response = client.models.generate_content(
        model=settings.model, contents=contents, config=config
    )
    print_response("request 1", response)

    if not response.function_calls:
        return

    model_turn = response.candidates[0].content if response.candidates else None
    if model_turn is None:
        print("model asked for a tool but returned no content")
        return

    call = response.function_calls[0]
    result = get_score()
    print(f"tool call: {call.name}({call.args}) -> {result}")

    contents.append(model_turn)
    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_function_response(
                    name=GET_SCORE_NAME, response={"result": result}
                )
            ],
        )
    )

    response = client.models.generate_content(
        model=settings.model, contents=contents, config=config
    )
    print_response("request 2", response)


if __name__ == "__main__":
    main()

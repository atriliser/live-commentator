import os

from google import genai
from google.genai import types

MODEL = os.environ["GEMINI_MODEL"]

SYSTEM_INSTRUCTION = (
    "You are a live football commentator. "
    "Write one short, energetic sentence in English about the event."
)
EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."


def main() -> None:
    client = genai.Client()
    response = client.models.generate_content(
        model=MODEL,
        contents=EVENT,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            max_output_tokens=200,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.MINIMAL
            ),
        ),
    )
    print(response.text)
    print(response.usage_metadata)
    if response.candidates:
        print(response.candidates[0].finish_reason)


if __name__ == "__main__":
    main()

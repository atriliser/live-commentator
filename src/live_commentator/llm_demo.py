from google import genai

from live_commentator.commentary import Commentator
from live_commentator.gemini import GeminiCommentator, load_gemini_settings

EVENT = "Minute 65. Kylian Mbappe (France) scores from 25 meters. France 4 - 1 Croatia."


def main() -> None:
    commentator: Commentator = GeminiCommentator(genai.Client(), load_gemini_settings())
    for limit in (200, 5):
        result = commentator.comment_on(EVENT, max_output_tokens=limit)
        print(f"max_output_tokens={limit}:", result)


if __name__ == "__main__":
    main()

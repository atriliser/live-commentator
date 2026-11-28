from google.genai import types


def is_publishable(finish_reason: types.FinishReason | None) -> bool:
    return finish_reason == types.FinishReason.STOP

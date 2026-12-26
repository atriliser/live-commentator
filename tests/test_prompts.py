import pytest

from live_commentator.commentary import SYSTEM_INSTRUCTION
from live_commentator.prompts import load_prompt


def test_prompt_is_loaded_without_surrounding_whitespace() -> None:
    prompt = load_prompt("commentator_v1")

    assert prompt.startswith("You are a live football commentator.")
    assert prompt == prompt.strip()


def test_unknown_prompt_fails_loudly() -> None:
    with pytest.raises(FileNotFoundError):
        load_prompt("no_such_prompt")


def test_commentator_uses_v3() -> None:
    assert SYSTEM_INSTRUCTION == load_prompt("commentator_v3")

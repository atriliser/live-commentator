"""Prompts are stored as text files next to this module, one file per version."""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent


def load_prompt(name: str) -> str:
    """Return the text of prompts/<name>.md, for example "commentator_v2"."""
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()

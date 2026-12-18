import json
from pathlib import Path

from pydantic import TypeAdapter

from live_commentator.statsbomb.models import ShotEvent, StatsBombEvent


def test_parse_goal_shot(sample_goals_path: Path) -> None:
    raw = json.loads(sample_goals_path.read_text(encoding="utf-8"))

    event = TypeAdapter(StatsBombEvent).validate_python(raw)

    assert type(event) is ShotEvent
    assert event.shot.outcome.name == "Goal"

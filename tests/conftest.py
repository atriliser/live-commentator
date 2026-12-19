import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import TypeAdapter

from live_commentator.statsbomb.loader import load_events
from live_commentator.statsbomb.models import (
    BaseEvent,
    IdName,
    ShotEvent,
    StatsBombEvent,
)


@pytest.fixture
def sample_events_path() -> Path:
    return Path(__file__).parent / "fixtures" / "events_8658_sample.json"


@pytest.fixture
def sample_goals_path() -> Path:
    return Path(__file__).parent / "fixtures" / "shot_goal_8658.json"


@pytest.fixture
def sample_events(sample_events_path: Path) -> list[StatsBombEvent]:
    return load_events(sample_events_path)


@pytest.fixture
def sample_raw_events(sample_events_path: Path) -> list[dict[str, Any]]:
    raw: list[dict[str, Any]] = json.loads(
        sample_events_path.read_text(encoding="utf-8")
    )
    return raw


def build_event(type_name: str, period: int = 1, team: str = "France") -> BaseEvent:
    """Build a minimal event; only type, period and team are meaningful."""
    team_ref = IdName(id=1, name=team)
    return BaseEvent(
        id=f"{type_name}-{period}-{team}",
        type=IdName(id=0, name=type_name),
        team=team_ref,
        index=1,
        period=period,
        timestamp="00:00:00.000",
        minute=0,
        second=0,
        possession_team=team_ref,
        possession=1,
        play_pattern=IdName(id=1, name="Regular Play"),
    )


@pytest.fixture
def make_event() -> Callable[..., BaseEvent]:
    return build_event


@pytest.fixture
def goal_shot(sample_goals_path: Path) -> ShotEvent:
    """Perisic's goal for Croatia (27')."""
    raw = json.loads(sample_goals_path.read_text(encoding="utf-8"))
    adapter: TypeAdapter[StatsBombEvent] = TypeAdapter(StatsBombEvent)
    event = adapter.validate_python(raw)
    assert isinstance(event, ShotEvent)
    return event


@pytest.fixture
def missed_shot(goal_shot: ShotEvent) -> ShotEvent:
    """The same shot, but off target."""
    details = goal_shot.shot.model_copy(update={"outcome": IdName(id=98, name="Off T")})
    return goal_shot.model_copy(update={"shot": details})

import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from live_commentator.event_filter import EventFilter
from live_commentator.statsbomb.models import (
    BaseEvent,
    IdName,
    ShotEvent,
    StatsBombEvent,
)


def make_event(type_name: str, period: int = 1, team: str = "France") -> BaseEvent:
    """Build a minimal event; only type, period and team matter for the filter."""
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


def load_goal_shot(path: Path) -> ShotEvent:
    raw = json.loads(path.read_text(encoding="utf-8"))
    adapter: TypeAdapter[StatsBombEvent] = TypeAdapter(StatsBombEvent)
    event = adapter.validate_python(raw)
    assert isinstance(event, ShotEvent)
    return event


@pytest.mark.parametrize(
    ("type_name", "expected"),
    [
        ("Pass", None),
        ("Pressure", None),
        ("Own Goal Against", None),
        ("Own Goal For", 5),
        ("Substitution", 2),
    ],
)
def test_importance_by_type(type_name: str, expected: int | None) -> None:
    assert EventFilter().importance(make_event(type_name)) == expected


def test_goal_shot_is_most_important(sample_goals_path: Path) -> None:
    goal = load_goal_shot(sample_goals_path)

    assert EventFilter().importance(goal) == 5


def test_missed_shot_gets_base_importance(sample_goals_path: Path) -> None:
    goal = load_goal_shot(sample_goals_path)
    missed_details = goal.shot.model_copy(
        update={"outcome": IdName(id=98, name="Off T")}
    )
    missed = goal.model_copy(update={"shot": missed_details})

    assert EventFilter().importance(missed) == 3


def test_half_start_announced_once_per_period() -> None:
    event_filter = EventFilter()

    assert event_filter.importance(make_event("Half Start", 1, "France")) == 2
    assert event_filter.importance(make_event("Half Start", 1, "Croatia")) is None
    assert event_filter.importance(make_event("Half Start", 2, "France")) == 2
    assert event_filter.importance(make_event("Half Start", 2, "Croatia")) is None

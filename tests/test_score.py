from collections.abc import Callable

import pytest

from live_commentator.score import ScoreTracker, is_goal
from live_commentator.statsbomb.models import BaseEvent, IdName, ShotEvent


@pytest.mark.parametrize(
    ("type_name", "expected"),
    [
        ("Own Goal For", True),
        ("Own Goal Against", False),
        ("Pass", False),
    ],
)
def test_is_goal_by_type(
    make_event: Callable[..., BaseEvent], type_name: str, expected: bool
) -> None:
    assert is_goal(make_event(type_name)) is expected


def test_goal_shot_is_goal(goal_shot: ShotEvent) -> None:
    assert is_goal(goal_shot) is True


def test_missed_shot_is_not_goal(missed_shot: ShotEvent) -> None:
    assert is_goal(missed_shot) is False


def test_score_counts_shots_and_own_goals(
    make_event: Callable[..., BaseEvent], goal_shot: ShotEvent
) -> None:
    france_goal = goal_shot.model_copy(update={"team": IdName(id=771, name="France")})
    tracker = ScoreTracker()

    for event in [
        france_goal,  # France 1:0
        goal_shot,  # Croatia's goal from the fixture -> 1:1
        make_event("Own Goal For", team="France"),  # 2:1
        make_event("Pass", team="Croatia"),  # no change
    ]:
        tracker.update(event)

    assert tracker.goals("France") == 2
    assert tracker.goals("Croatia") == 1


def test_team_without_goals_has_zero() -> None:
    assert ScoreTracker().goals("France") == 0


def test_score_line_shows_both_teams(
    make_event: Callable[..., BaseEvent], goal_shot: ShotEvent
) -> None:
    tracker = ScoreTracker()

    tracker.update(make_event("Starting XI", team="France"))
    assert tracker.score_line() is None  # only one team is known so far

    tracker.update(make_event("Starting XI", team="Croatia"))
    assert tracker.score_line() == "France 0 - 0 Croatia"

    tracker.update(goal_shot)  # Perisic scores for Croatia
    assert tracker.score_line() == "France 0 - 1 Croatia"


def test_lead_line_and_opponent(make_event: Callable[..., BaseEvent]) -> None:
    tracker = ScoreTracker()
    tracker.update(make_event("Starting XI", team="France"))
    assert tracker.lead_line() is None
    assert tracker.opponent("France") is None

    tracker.update(make_event("Starting XI", team="Croatia"))
    assert tracker.lead_line() == "The teams are level"
    assert tracker.opponent("France") == "Croatia"

    tracker.update(make_event("Own Goal For", team="Croatia"))
    assert tracker.lead_line() == "Croatia lead by 1"

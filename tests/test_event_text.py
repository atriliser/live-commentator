from collections.abc import Callable

import pytest

from live_commentator.event_text import describe_event
from live_commentator.score import ScoreTracker
from live_commentator.statsbomb.models import BaseEvent, IdName, ShotEvent


@pytest.fixture
def tracker(make_event: Callable[..., BaseEvent]) -> ScoreTracker:
    """France 1 - 0 Croatia."""
    tracker = ScoreTracker()
    tracker.update(make_event("Own Goal For", team="France"))
    tracker.update(make_event("Starting XI", team="Croatia"))
    return tracker


SCORE = " Score: France 1 - 0 Croatia. France lead by 1."


def test_goal_shot(goal_shot: ShotEvent, tracker: ScoreTracker) -> None:
    tracker.update(goal_shot)
    assert describe_event(goal_shot, tracker) == (
        "28' - Ivan Perišić (Croatia) scores."
        " Score: France 1 - 1 Croatia. The teams are level."
    )


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [
        ("Off T", "misses the goal"),
        ("Saved", "saved by the France goalkeeper"),
        ("Blocked", "blocked by a defender"),
        ("New outcome", "New outcome"),
    ],
)
def test_shot_outcome(
    missed_shot: ShotEvent, tracker: ScoreTracker, outcome: str, expected: str
) -> None:
    shot = missed_shot.shot.model_copy(update={"outcome": IdName(id=1, name=outcome)})
    event = missed_shot.model_copy(update={"shot": shot})
    assert describe_event(event, tracker) == (
        f"28' - Ivan Perišić (Croatia) shoots: {expected}.{SCORE}"
    )


def test_own_goal_has_no_player(
    make_event: Callable[..., BaseEvent], tracker: ScoreTracker
) -> None:
    event = make_event("Own Goal For", team="France").model_copy(update={"minute": 17})
    assert describe_event(event, tracker) == (
        f"18' - Own goal, the goal is awarded to France.{SCORE}"
    )


def test_substitution(
    make_event: Callable[..., BaseEvent], tracker: ScoreTracker
) -> None:
    event = make_event("Substitution", team="Croatia").model_copy(
        update={"minute": 80, "player": IdName(id=1, name="Ivan Perišić")}
    )
    assert describe_event(event, tracker) == (
        f"81' - Substitution for Croatia: Ivan Perišić goes off.{SCORE}"
    )


@pytest.mark.parametrize(
    ("type_name", "period", "expected"),
    [
        ("Half Start", 2, "The second half begins."),
        ("Half End", 1, "Half-time, the first half is over."),
        ("Half End", 2, "Full-time whistle, the second half is over."),
    ],
)
def test_periods(
    make_event: Callable[..., BaseEvent],
    tracker: ScoreTracker,
    type_name: str,
    period: int,
    expected: str,
) -> None:
    event = make_event(type_name, period=period)
    assert describe_event(event, tracker) == expected + SCORE


def test_without_score(make_event: Callable[..., BaseEvent]) -> None:
    assert (
        describe_event(make_event("Half Start"), ScoreTracker())
        == "Kick-off, the match begins."
    )

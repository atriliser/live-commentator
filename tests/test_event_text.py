from collections.abc import Callable

from live_commentator.event_text import describe_event
from live_commentator.statsbomb.models import BaseEvent, IdName, ShotEvent

SCORE = "France 1 - 1 Croatia"


def test_goal_shot(goal_shot: ShotEvent) -> None:
    assert describe_event(goal_shot, SCORE) == (
        "28' - Ivan Perišić (Croatia) scores. Score: France 1 - 1 Croatia."
    )


def test_missed_shot(missed_shot: ShotEvent) -> None:
    assert describe_event(missed_shot, SCORE) == (
        "28' - Ivan Perišić (Croatia) shoots, outcome: Off T."
        " Score: France 1 - 1 Croatia."
    )


def test_own_goal_has_no_player(make_event: Callable[..., BaseEvent]) -> None:
    event = make_event("Own Goal For", team="France").model_copy(update={"minute": 17})
    assert describe_event(event, "France 1 - 0 Croatia") == (
        "18' - Own goal, the goal is awarded to France. Score: France 1 - 0 Croatia."
    )


def test_substitution(make_event: Callable[..., BaseEvent]) -> None:
    event = make_event("Substitution", team="Croatia").model_copy(
        update={"minute": 80, "player": IdName(id=1, name="Ivan Perišić")}
    )
    assert describe_event(event, SCORE) == (
        "81' - Substitution for Croatia: Ivan Perišić goes off."
        " Score: France 1 - 1 Croatia."
    )


def test_half_start(make_event: Callable[..., BaseEvent]) -> None:
    assert describe_event(make_event("Half Start", period=2), SCORE) == (
        "The second half begins. Score: France 1 - 1 Croatia."
    )


def test_first_half_end_is_half_time(make_event: Callable[..., BaseEvent]) -> None:
    assert describe_event(make_event("Half End", period=1), SCORE) == (
        "Half-time, the first half is over. Score: France 1 - 1 Croatia."
    )


def test_second_half_end_is_full_time(make_event: Callable[..., BaseEvent]) -> None:
    assert describe_event(make_event("Half End", period=2), SCORE) == (
        "Full-time whistle, the second half is over. Score: France 1 - 1 Croatia."
    )


def test_without_score(make_event: Callable[..., BaseEvent]) -> None:
    assert (
        describe_event(make_event("Half Start"), None) == "Kick-off, the match begins."
    )

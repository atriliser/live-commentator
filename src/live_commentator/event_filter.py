"""Decide which match events are worth an LLM commentary."""

from live_commentator.score import is_goal
from live_commentator.statsbomb.models import BaseEvent

# Base importance (1-5) for event types we comment on.
# A type missing from this table is never commented on
# (e.g. "Pass", "Pressure", "Own Goal Against").
BASE_IMPORTANCE: dict[str, int] = {
    "Shot": 3,  # a regular shot; a goal is upgraded to 5 in the filter
    "Own Goal For": 5,  # the scoring side of an own goal
    "Substitution": 2,
    "Half Start": 2,  # recorded once per team -> deduplicated in the filter
    "Half End": 2,  # same as Half Start
}

GOAL_IMPORTANCE = 5

# Event types StatsBomb records once per team; we announce them once per period.
PER_TEAM_EVENT_TYPES = frozenset({"Half Start", "Half End"})


class EventFilter:
    """Stateful filter: one instance per match."""

    def __init__(self) -> None:
        # (event type name, period) pairs already announced
        self._announced: set[tuple[str, int]] = set()

    def importance(self, event: BaseEvent) -> int | None:
        """Return importance if the event deserves a commentary, otherwise None."""
        type_name = event.type.name
        base = BASE_IMPORTANCE.get(type_name)
        if base is None:
            return None

        if type_name in PER_TEAM_EVENT_TYPES:
            key = (type_name, event.period)
            if key in self._announced:
                return None
            self._announced.add(key)
            return base

        if is_goal(event):
            return GOAL_IMPORTANCE

        return base

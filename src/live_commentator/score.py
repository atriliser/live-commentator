"""Track the match score from StatsBomb events."""

from live_commentator.statsbomb.models import BaseEvent, ShotEvent


def is_goal(event: BaseEvent) -> bool:
    """True if the event awards a goal to event.team.

    A goal comes either from a shot with outcome "Goal" or from an own goal.
    StatsBomb records an own goal as a pair; "Own Goal For" belongs to the team
    that gets the goal, "Own Goal Against" to the team that concedes it.
    """
    if isinstance(event, ShotEvent):
        return event.shot.outcome.name == "Goal"
    return event.type.name == "Own Goal For"


class ScoreTracker:
    """Stateful score: one instance per match."""

    def __init__(self) -> None:
        # team name -> goals scored
        self._goals: dict[str, int] = {}

    def update(self, event: BaseEvent) -> None:
        team = event.team.name
        self._goals.setdefault(team, 0)
        if is_goal(event):
            self._goals[team] += 1

    def goals(self, team: str) -> int:
        return self._goals.get(team, 0)

    def score_line(self) -> str | None:
        if len(self._goals) != 2:
            return None
        (first, first_goals), (second, second_goals) = self._goals.items()
        return f"{first} {first_goals} - {second_goals} {second}"

    def lead_line(self) -> str | None:
        """Who leads and by how much, so that the LLM does not have to subtract."""
        if len(self._goals) != 2:
            return None
        (first, first_goals), (second, second_goals) = self._goals.items()
        if first_goals == second_goals:
            return "The teams are level"
        leader = first if first_goals > second_goals else second
        return f"{leader} lead by {abs(first_goals - second_goals)}"

    def opponent(self, team: str) -> str | None:
        """The other team, or None while only one team is known."""
        others = [name for name in self._goals if name != team]
        return others[0] if len(others) == 1 else None

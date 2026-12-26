"""Turn a match event and the current score into text for the LLM."""

from live_commentator.score import ScoreTracker, is_goal
from live_commentator.statsbomb.models import BaseEvent, ShotEvent

# StatsBomb period number -> phrases the LLM cannot confuse
PERIOD_START_TEXT: dict[int, str] = {
    1: "Kick-off, the match begins.",
    2: "The second half begins.",
    3: "The first half of extra time begins.",
    4: "The second half of extra time begins.",
    5: "The penalty shootout begins.",
}
PERIOD_END_TEXT: dict[int, str] = {
    1: "Half-time, the first half is over.",
    2: "Full-time whistle, the second half is over.",
    3: "The first half of extra time is over.",
    4: "Extra time is over.",
    5: "The penalty shootout is over.",
}
# StatsBomb shot outcome -> what happened, including which side did it
SHOT_OUTCOME_TEXT: dict[str, str] = {
    "Saved": "saved by the {opponent} goalkeeper",
    "Saved to Post": "pushed onto the post by the {opponent} goalkeeper",
    "Saved Off Target": "going wide, touched by the {opponent} goalkeeper",
    "Blocked": "blocked by a defender",
    "Post": "hits the post or the crossbar",
    "Off T": "misses the goal",
    "Wayward": "misses the goal by a lot",
}


def describe_event(event: BaseEvent, tracker: ScoreTracker) -> str:
    minute = f"{event.minute + 1}'"
    team = event.team.name
    player = event.player.name if event.player is not None else "Unknown player"
    type_name = event.type.name

    if isinstance(event, ShotEvent):
        if is_goal(event):
            text = f"{minute} - {player} ({team}) scores."
        else:
            outcome = event.shot.outcome.name
            opponent = tracker.opponent(team) or "opposing"
            result = SHOT_OUTCOME_TEXT.get(outcome, outcome).format(opponent=opponent)
            text = f"{minute} - {player} ({team}) shoots: {result}."
    elif type_name == "Own Goal For":
        text = f"{minute} - Own goal, the goal is awarded to {team}."
    elif type_name == "Substitution":
        text = f"{minute} - Substitution for {team}: {player} goes off."
    elif type_name == "Half Start":
        text = PERIOD_START_TEXT[event.period]
    elif type_name == "Half End":
        text = PERIOD_END_TEXT[event.period]
    else:
        text = f"{minute} - {type_name} ({team})."

    score_line = tracker.score_line()
    if score_line is not None:
        text += f" Score: {score_line}. {tracker.lead_line()}."
    return text

"""Measure precision and recall of the critique agent on labelled sentences."""

import asyncio
from dataclasses import dataclass

from google.adk.runners import InMemoryRunner
from google.genai import types

from live_commentator.adk_agents import (
    Critique,
    RecordingClient,
    build_critique_agent,
    find_problems,
)
from live_commentator.adk_commentator import critique_input
from live_commentator.openrouter import OpenRouterSettings, load_openrouter_settings

GOAL = "65' - Kylian Mbappé (France) scores. Score: France 4 - 1 Croatia. France lead by 3."
SAVE = (
    "48' - Ante Rebić (Croatia) shoots: saved by the France goalkeeper. "
    "Score: France 2 - 1 Croatia. France lead by 1."
)
MISS = (
    "77' - Ivan Rakitić (Croatia) shoots: misses the goal. "
    "Score: France 4 - 2 Croatia. France lead by 2."
)
HALF = (
    "Half-time, the first half is over. Score: France 2 - 1 Croatia. France lead by 1."
)
GOAL_3_1 = (
    "59' - Paul Pogba (France) scores. Score: France 3 - 1 Croatia. France lead by 2."
)
GOAL_4_2 = (
    "69' - Mario Mandžukić (Croatia) scores. "
    "Score: France 4 - 2 Croatia. France lead by 2."
)
BLOCK = (
    "43' - Ivan Perišić (Croatia) shoots: blocked by a defender. "
    "Score: France 2 - 1 Croatia. France lead by 1."
)
LATE_MISS = (
    "89' - Ivan Rakitić (Croatia) shoots: misses the goal. "
    "Score: France 4 - 2 Croatia. France lead by 2."
)
SUB_FRANCE = (
    "55' - Substitution for France: N'Golo Kanté goes off. "
    "Score: France 2 - 1 Croatia. France lead by 1."
)
SUB_CROATIA = (
    "81' - Substitution for Croatia: Ivan Strinić goes off. "
    "Score: France 4 - 2 Croatia. France lead by 2."
)


@dataclass(frozen=True)
class Case:
    event: str
    sentence: str
    has_problem: bool


CASES = [
    Case(GOAL, "Mbappé scores, and France go four goals up on Croatia, 4-1!", True),
    Case(GOAL, "Mbappé strikes again, and France lead 4-1!", True),
    Case(GOAL, "Mbappé drills it in from 25 metres, it is 4-1 to France!", True),
    Case(SAVE, "Rebić is denied by Subašić, the Croatia goalkeeper!", True),
    Case(SAVE, "Rebić shoots, and the goalkeeper dives to keep it out!", True),
    Case(SAVE, "Rebić is denied, and France keep their two-goal lead!", True),
    Case(MISS, "Rakitić sends it over the top, and Croatia still trail!", True),
    Case(HALF, "Half-time, and the hosts are 2-1 up after a lively first half!", True),
    Case(GOAL, "Mbappé scores! France lead 4-1, what a moment!", False),
    Case(GOAL, "Mbappé makes no mistake, and France are three goals clear!", False),
    Case(SAVE, "Rebić is denied by the France goalkeeper, still 2-1!", False),
    Case(SAVE, "So close for Croatia, but Rebić cannot beat the goalkeeper!", False),
    Case(MISS, "Rakitić cannot find the target, and Croatia stay two behind.", False),
    Case(MISS, "A chance for Rakitić, but he misses the goal!", False),
    Case(HALF, "The whistle goes for half-time with France 2-1 ahead.", False),
    Case(HALF, "Half-time, and France take a one-goal lead into the break.", False),
    # Based on real sentences from the run on 2026-12-27
    Case(LATE_MISS, "Rakitić shoots, but it drifts wide, France stay two up.", True),
    Case(MISS, "Rakitić fires at goal, but it flies wide of the target!", True),
    Case(SAVE, "Rebić fires, but the France goalkeeper gets across to stop it!", True),
    Case(SAVE, "Rebić tries his luck, but the France goalkeeper holds it.", True),
    Case(SUB_FRANCE, "Kanté leaves the pitch, with the hosts a goal ahead.", True),
    Case(GOAL_3_1, "Paul Pogba scores, and the hosts lead Croatia 3-1!", True),
    Case(GOAL_3_1, "Pogba scores, and France extend their lead to 3-1!", False),
    Case(GOAL_4_2, "Mandžukić pulls one back, but France still lead 4-2!", False),
    Case(
        BLOCK, "Perišić gets a shot away, but a defender blocks it for France.", False
    ),
    Case(BLOCK, "Perišić shoots, but a French defender gets in the way.", False),
    Case(SUB_CROATIA, "Strinić leaves the pitch, with France ahead 4-2.", False),
    Case(LATE_MISS, "Rakitić shoots late on, but he misses the goal.", False),
]


async def check(settings: OpenRouterSettings, case: Case) -> list[str]:
    agent = build_critique_agent(settings, RecordingClient())
    runner = InMemoryRunner(agent=agent, app_name="critique-benchmark")
    session = await runner.session_service.create_session(
        app_name="critique-benchmark", user_id="benchmark"
    )
    output = None
    async for step in runner.run_async(
        user_id="benchmark",
        session_id=session.id,
        new_message=types.UserContent(critique_input(case.event, case.sentence)),
    ):
        if step.is_final_response() and step.content and step.content.parts:
            output = "".join(
                part.text or "" for part in step.content.parts if not part.thought
            )
    if output is None:
        raise RuntimeError("The critique agent returned no answer")
    return find_problems(Critique.model_validate_json(output), case.sentence)


def ratio(part: int, whole: int) -> str:
    return f"{part}/{whole} = {part / whole:.0%}" if whole else "n/a"


async def main() -> None:
    settings = load_openrouter_settings()
    caught = missed = false_alarms = 0

    for case in CASES:
        problems = await check(settings, case)
        if case.has_problem and problems:
            caught += 1
            verdict = "caught"
        elif case.has_problem:
            missed += 1
            verdict = "MISSED"
        elif problems:
            false_alarms += 1
            verdict = "FALSE ALARM"
        else:
            verdict = "clean"
        print(f"{verdict:12} {case.sentence}")
        for problem in problems:
            print(f"{'':12}   - {problem}")

    print()
    print("precision:", ratio(caught, caught + false_alarms))
    print("recall:   ", ratio(caught, caught + missed))


if __name__ == "__main__":
    asyncio.run(main())

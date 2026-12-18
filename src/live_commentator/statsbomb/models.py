from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Discriminator, Field, Tag

KNOWN_EVENT_TYPES = {"Starting XI", "Pass", "Shot"}


class StatsBombModel(BaseModel):
    model_config = ConfigDict(frozen=True, validate_by_name=True)


class IdName(StatsBombModel):
    id: int
    name: str


class BaseEvent(StatsBombModel):
    id: str
    type: IdName
    team: IdName
    index: int
    period: int
    timestamp: Annotated[str, Field(pattern=r"^\d{2}:\d{2}:\d{2}\.\d{3}$")]
    minute: int
    second: int
    possession_team: IdName
    possession: int
    play_pattern: IdName
    player: IdName | None = None
    location: tuple[float, float] | None = None
    position: IdName | None = None
    under_pressure: bool = False
    related_events: tuple[str, ...] = ()
    duration: float | None = None


class LineupEntry(StatsBombModel):
    player: IdName
    position: IdName
    jersey_number: int


class Tactics(StatsBombModel):
    formation: int
    lineup: tuple[LineupEntry, ...]


class StartingXIEvent(BaseEvent):
    tactics: Tactics


class PassDetails(StatsBombModel):
    recipient: IdName | None = None
    length: float
    angle: float
    end_location: tuple[float, float]
    height: IdName
    outcome: IdName | None = None


class PassEvent(BaseEvent):
    player: IdName
    position: IdName
    location: tuple[float, float]
    pass_: PassDetails = Field(alias="pass")


class ShotDetails(StatsBombModel):
    outcome: IdName
    type: IdName


class ShotEvent(BaseEvent):
    player: IdName
    shot: ShotDetails


def event_type_name(v: Any) -> str | None:
    if isinstance(v, BaseEvent):
        return v.type.name
    if not isinstance(v, dict) or "type" not in v:
        return None
    if (
        not isinstance(v["type"], dict)
        or "name" not in v["type"]
        or not isinstance(v["type"]["name"], str)
    ):
        return None

    return v["type"]["name"]


def event_tag(v: Any) -> str | None:
    type_name = event_type_name(v)
    if type_name is None:
        return None
    if type_name in KNOWN_EVENT_TYPES:
        return type_name
    return "other"


StatsBombEvent = Annotated[
    Annotated[PassEvent, Tag("Pass")]
    | Annotated[StartingXIEvent, Tag("Starting XI")]
    | Annotated[ShotEvent, Tag("Shot")]
    | Annotated[BaseEvent, Tag("other")],
    Discriminator(event_tag),
]

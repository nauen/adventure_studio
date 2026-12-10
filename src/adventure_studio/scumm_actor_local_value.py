"""The classic interpreter's per-actor signed word value slots."""

from dataclasses import dataclass
import re


ACTOR_VALUE_SET_KIND = "Eigenen Wert einer Figur setzen"
ACTOR_VALUE_READ_KIND = "Eigenen Wert einer Figur übernehmen"

_SLOT_COUNT = 27  # ScummVM Actor::_animVariable and getAnimVar/setAnimVar.


@dataclass(frozen=True)
class ActorLocalValue:
    actor: str
    slot: int

    def __post_init__(self):
        if not isinstance(self.actor, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor) is None:
            raise ValueError("Bitte eine gültige Figur wählen.")
        if type(self.slot) is not int or not 1 <= self.slot <= _SLOT_COUNT:
            raise ValueError("Der native Figurenwert braucht einen Platz von 1 bis 27.")

    def read(self) -> str:
        return f"getActorAnimVar({self.actor},{self.slot-1})"

    def write(self, value: int) -> tuple[str, str, str]:
        if type(value) is not int or not -32768 <= value <= 32767:
            raise ValueError("Der Figurenwert muss ein ganzzahliger SCUMM-Wert sein.")
        return (f"setCurrentActor({self.actor});",
                f"setActorAnimVar({self.slot-1},{value});",
                "setCurrentActor(VAR_EGO);")


@dataclass(frozen=True)
class ActorLocalWriteStep:
    ref: ActorLocalValue
    value: int

    def __post_init__(self):
        if not isinstance(self.ref, ActorLocalValue):
            raise ValueError("Bitte einen Figurenwert wählen.")
        self.ref.write(self.value)


@dataclass(frozen=True)
class ActorLocalReadStep:
    ref: ActorLocalValue
    name: str

    def __post_init__(self):
        if not isinstance(self.ref, ActorLocalValue):
            raise ValueError("Bitte einen Figurenwert wählen.")

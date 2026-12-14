"""Distinct classic v6 queued turn and automatic-turn policy commands."""
from dataclasses import dataclass
import re

TURN_FIGURE_KIND = "Figur zur Richtung wenden"
HOLD_FIGURE_FACING_KIND = "Automatische Figurendrehung sperren"
RELEASE_FIGURE_FACING_KIND = "Automatische Figurendrehung freigeben"
_CARDINAL = {"N": 0, "E": 90, "S": 180, "W": 270}


def _actor(value):
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value) is None:
        raise ValueError("Für die Wendung eine vorhandene Figur wählen.")


@dataclass(frozen=True)
class QueuedActorTurnStep:
    actor_id: str
    direction: str

    def __post_init__(self):
        _actor(self.actor_id)
        if not isinstance(self.direction, str) or self.direction not in _CARDINAL:
            raise ValueError("Für die Wendung eine Blickrichtung wählen.")

    def scummc(self):
        return f"setCurrentActor({self.actor_id});", f"actorTurnToDirection({_CARDINAL[self.direction]});"


@dataclass(frozen=True)
class ActorTurnPolicyStep:
    actor_id: str
    enabled: bool

    def __post_init__(self):
        _actor(self.actor_id)
        if type(self.enabled) is not bool:
            raise ValueError("Die automatische Drehung freigeben oder sperren.")

    def scummc(self):
        command = "setActorIgnoreTurnsOff" if self.enabled else "setActorIgnoreTurnsOn"
        return f"setCurrentActor({self.actor_id});", f"{command}();"


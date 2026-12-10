"""The classic actor width controls default approach distance, not drawn width."""
from dataclasses import dataclass
import re

ACTOR_APPROACH_WIDTH_SET = "Annäherungsbreite einer Figur setzen"
ACTOR_APPROACH_WIDTH_READ = "Annäherungsbreite einer Figur als Spielwert speichern"


def _actor_symbol(actor):
    if not isinstance(actor, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", actor) is None:
        raise ValueError("Für die Annäherungsbreite eine vorhandene Figur wählen.")


@dataclass(frozen=True)
class SetActorApproachWidthStep:
    actor_id: str
    width: int

    def __post_init__(self):
        _actor_symbol(self.actor_id)
        # Native save format: ScummVM actor.cpp stores _width as uint16.
        if type(self.width) is not int or not 0 <= self.width <= 65535:
            raise ValueError("Die Annäherungsbreite braucht eine ganze Zahl von 0 bis 65535.")

    def scummc(self):
        if self.width <= 32767:
            width = str(self.width)
        else:
            high, low = divmod(self.width, 1000)
            # Prevent ScummC from folding this to a signed pushWord.
            width = f"(VAR_ROOM - VAR_ROOM + {high}) * 1000 + {low}"
        return f"setCurrentActor({self.actor_id});", f"setActorWidth({width});"


@dataclass(frozen=True)
class SampleActorApproachWidthStep:
    actor_id: str
    name: str

    def __post_init__(self):
        _actor_symbol(self.actor_id)

    def scummc(self):
        return f"getActorWidth({self.actor_id})"

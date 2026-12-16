"""Classic-v6 actor path mode, with no authored change to the scale value."""
from dataclasses import dataclass
import re


ACTOR_FREE_PATH_KIND = "Figur frei außerhalb der Laufbereiche bewegen"
ACTOR_FOLLOW_PATH_KIND = "Figur wieder an Laufbereiche binden"
ACTOR_PATH_KINDS = (ACTOR_FREE_PATH_KIND, ACTOR_FOLLOW_PATH_KIND)


@dataclass(frozen=True)
class ActorPathPolicyStep:
    actor_id: str
    follow: bool

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor_id) is None:
            raise ValueError("Für die Wegführung eine vorhandene Figur wählen.")
        if type(self.follow) is not bool:
            raise ValueError("Freie oder an Laufbereiche gebundene Wegführung wählen.")

    @property
    def kind(self):
        return ACTOR_FOLLOW_PATH_KIND if self.follow else ACTOR_FREE_PATH_KIND

    def scummc(self):
        command = "setActorFollowBoxes" if self.follow else "setActorIgnoreBoxes"
        return f"setCurrentActor({self.actor_id});", f"{command}();"

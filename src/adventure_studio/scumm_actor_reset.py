"""Reset a native actor without replacing its costume or moving it to another room."""
from dataclasses import dataclass
import re


ACTOR_RESET_KIND = "Figurzustand zurücksetzen"
ACTOR_RESET_MODES = (
    ("Figurzustand zurücksetzen, Blickrichtung behalten", "keep_heading"),
    ("Figurzustand zurücksetzen und nach Süden drehen", "face_south"),
    ("Nur Standard-Animationsrollen wiederherstellen", "animation_roles"),
)

_COMMANDS = {
    "keep_heading": "initActor",
    "face_south": "initActorQuick",
    "animation_roles": "setActorDefaultFrames",
}


@dataclass(frozen=True)
class ActorResetStep:
    actor_id: str
    mode: str = "keep_heading"

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor_id) is None:
            raise ValueError("Für das Zurücksetzen eine vorhandene Figur wählen.")
        if not isinstance(self.mode, str) or self.mode not in _COMMANDS:
            raise ValueError("Bitte wählen, was bei der Figur zurückgesetzt wird.")

    def scummc(self):
        return f"setCurrentActor({self.actor_id});", f"{_COMMANDS[self.mode]}();"


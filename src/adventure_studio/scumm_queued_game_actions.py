"""Operations for the classic native sentence queue, used by background cues."""
from dataclasses import dataclass
import re

from .scumm_verb_presentation import SCREEN_VERBS


AUTHORED_PLAYER_COMMAND_KIND = "Spieleraktion einplanen"
AUTHORED_PLAYER_VERBS = {**SCREEN_VERBS, "WalkTo": "Gehen zu"}


@dataclass(frozen=True)
class AuthoredPlayerCommand:
    verb: str
    target: str

    def __post_init__(self):
        if not isinstance(self.verb, str) or self.verb not in AUTHORED_PLAYER_VERBS:
            raise ValueError("Bitte ein Spielverb wählen.")
        if not isinstance(self.target, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.target):
            raise ValueError("Bitte ein Objekt im Raum wählen.")

    def scummc(self, room, indent, *, resource_room=False):
        # Wait immediately before appending, so a second cue sees the occupied
        # native queue. A local cue is discarded on leaving its room.
        room_var = "VAR_ROOM_RESOURCE" if resource_room else "VAR_ROOM"
        return (f"{indent}waitForSentence();\n"
                f"{indent}if ({room_var} == {room}) doSentence({self.verb},{self.target},0,0);\n")


QUEUED_GAME_ACTIONS = {
    "wait": ("Auf geplante Spielaktionen warten", "waitForSentence"),
    "stop": ("Geplante Spielaktionen abbrechen", "stopSentence"),
}


@dataclass(frozen=True)
class QueuedGameActionStep:
    operation: str

    def __post_init__(self):
        if not isinstance(self.operation, str) or self.operation not in QUEUED_GAME_ACTIONS:
            raise ValueError("Unbekannte Aktion für geplante Spielaktionen.")

    @property
    def label(self):
        return QUEUED_GAME_ACTIONS[self.operation][0]

    def scummc(self, indent):
        builtin = QUEUED_GAME_ACTIONS[self.operation][1]
        return f"{indent}{builtin}();\n"

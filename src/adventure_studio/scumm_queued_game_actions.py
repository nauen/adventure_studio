"""Operations for the classic native sentence queue, used by background cues."""
from dataclasses import dataclass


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

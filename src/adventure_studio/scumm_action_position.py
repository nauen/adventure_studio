"""Read a named action's native on-screen position, not its authored default."""

from dataclasses import dataclass

from .scumm_verb_presentation import CUSTOM_VERB_ID, SCREEN_VERBS


ACTION_POSITION_KIND = "Position einer Spielaktion als Spielwert speichern"
ACTION_POSITION_AXES = {"x": ("X-Anker", "getVerbX"), "y": ("Y-Oberkante", "getVerbY")}


@dataclass(frozen=True)
class SampleActionPositionStep:
    name: str
    verb: str
    axis: str

    def __post_init__(self):
        if not isinstance(self.verb, str) or (
            self.verb not in SCREEN_VERBS and not CUSTOM_VERB_ID.fullmatch(self.verb)
        ):
            raise ValueError("Bitte eine Spielaktion der Aktionsleiste wählen.")
        if not isinstance(self.axis, str) or self.axis not in ACTION_POSITION_AXES:
            raise ValueError("Bitte X-Anker oder Y-Oberkante wählen.")

    def scummc(self):
        return f"{ACTION_POSITION_AXES[self.axis][1]}({self.verb})"

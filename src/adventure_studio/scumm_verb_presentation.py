"""Presentation of the existing classic v6 verbs, not their game logic."""
from dataclasses import dataclass

from .scumm_room_notice import RoomNoticeStep, room_notice_literal


VERB_PRESENTATION_KIND = "Spielverb beschriften oder Taste ändern"
# Only visible classic verbs: the Road bootstrap keeps WalkTo as the
# default sentence action but never turns its verb slot on.
SCREEN_VERBS = {
    "Give": "Geben", "PickUp": "Aufnehmen", "Use": "Benutzen", "Open": "Öffnen",
    "LookAt": "Ansehen", "Push": "Drücken", "Close": "Schließen", "TalkTo": "Sprechen",
    "Pull": "Ziehen",
}
SPECIAL_KEYS = {"Keine Taste": 0, "Rücktaste": 8, "Tab": 9, "Enter": 13,
                "Leertaste": 32, "Entf": 127}


@dataclass(frozen=True)
class VerbPresentationStep:
    verb: str
    label: str | None = None
    key: int | None = None

    def __post_init__(self):
        if not isinstance(self.verb, str) or self.verb not in SCREEN_VERBS:
            raise ValueError("Bitte ein vorhandenes Spielverb wählen.")
        if self.label is None and self.key is None:
            raise ValueError("Bitte die Beschriftung oder Tastenzuordnung ändern.")
        if self.label is not None:
            RoomNoticeStep(self.label, presentation="raster")
        if self.key is not None and (type(self.key) is not int or not 0 <= self.key <= 255):
            raise ValueError("Das Tastenkürzel braucht einen darstellbaren SCUMM-Tastenwert.")


def key_from_form(value):
    if not value:
        return None
    if isinstance(value, str) and value in SPECIAL_KEYS:
        return SPECIAL_KEYS[value]
    if isinstance(value, str) and len(value) == 1 and value.isascii() and value.isprintable():
        return ord(value.lower())
    raise ValueError("Bitte ein einzelnes Tastenkürzel oder „Keine Taste“ wählen.")


def key_for_form(value):
    if value is None:
        return None
    return next((name for name, code in SPECIAL_KEYS.items() if code == value), chr(value))


def emit_verb_presentation(step, indent, byte_for=None):
    commands = [f"setCurrentVerb({step.verb});"]
    if step.label is not None:
        commands.append(f"setVerbName({room_notice_literal(step.label, byte_for)});")
    if step.key is not None:
        commands.append(f"setVerbKey({step.key});")
    commands.append("redrawVerb();")
    return "".join(indent + line + "\n" for line in commands)

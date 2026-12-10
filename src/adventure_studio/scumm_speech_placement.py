"""Per-line native subtitle placement, separate from speaker color and sound."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SpeechPlacement:
    x: int
    y: int
    alignment: str = "left"
    clip_right: int | None = None

    def __post_init__(self):
        if any(type(value) is not int or not -32768 <= value <= 32767 for value in (self.x, self.y)):
            raise ValueError("Für die feste Position des Sprechtexts zwei ganzzahlige SCUMM-Koordinaten wählen.")
        if self.alignment not in ("left", "center"):
            raise ValueError("Den Sprechtext linksbündig oder zentriert ausrichten.")
        if self.clip_right is not None and (type(self.clip_right) is not int or
                                            not -32768 <= self.clip_right <= 32767):
            raise ValueError("Die rechte Grenze des Sprechtexts benötigt eine SCUMM-Koordinate.")


def positioned_speech_commands(placement, actor, encoded_text, *, thought=False):
    """Use the real speaker's native print channel; encoded_text is already quoted.

    An encoded classic voice tag is passed through unchanged. The render
    setting does not replace the actor's speaking color or VOC mouth marks.
    """
    if not isinstance(placement, SpeechPlacement):
        raise TypeError("Sprechtextposition braucht einen geprüften Layoutwert.")
    if actor is not None and (not isinstance(actor, str) or
                              re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", actor) is None):
        raise ValueError("Für den Sprechtext bitte eine vorhandene Figur auswählen.")
    begin = f"actorPrintBegin({actor});" if actor is not None else "egoPrintBegin();"
    commands = [begin, f"actorPrintAt({placement.x},{placement.y});",
                "actorPrintCenter();" if placement.alignment == "center" else "actorPrintLeft();"]
    if placement.clip_right is not None:
        commands.append(f"actorPrintClipped({placement.clip_right});")
    if thought:
        commands.append("actorPrintMumble();")
    commands += [f"actorPrint({encoded_text});", "waitForMessage();", "egoPrintBegin();"]
    return tuple(commands)

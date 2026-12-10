"""One spoken line at a fixed point in the native picture."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SpeechPlacement:
    x: int
    y: int
    alignment: str

    def __post_init__(self):
        # The existing v6 text position operands are signed script words.
        if any(type(n) is not int or not -32768 <= n <= 32767 for n in (self.x, self.y)):
            raise ValueError("Für die feste Position des Sprechtexts zwei ganzzahlige SCUMM-Koordinaten wählen.")
        if self.alignment not in ("left", "center"):
            raise ValueError("Den Sprechtext linksbündig oder zentriert ausrichten.")

    @classmethod
    def from_form(cls, x, y, alignment):
        if alignment not in ("left", "center"):
            return None
        values = tuple(int(v) if type(v) is float and v.is_integer() else v for v in (x, y))
        return cls(*values, alignment)


def emit_positioned_speech(placement, actor, encoded, indent, *, thought=False):
    """Use the native speaker channel, including any compiler-owned voice tag."""
    begin = f"actorPrintBegin({actor});" if actor is not None else "egoPrintBegin();"
    commands = [
        begin, f"actorPrintAt({placement.x},{placement.y});",
        "actorPrintCenter();" if placement.alignment == "center" else "actorPrintLeft();",
        *(["actorPrintMumble();"] if thought else []),
        f"actorPrint({encoded});", "waitForMessage();", "egoPrintBegin();",
    ]
    return "".join(indent + command + "\n" for command in commands)

"""One spoken line at a fixed point in the native picture."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SpeechPlacement:
    x: int
    y: int
    alignment: str
    clip_right: int | None = None

    def __post_init__(self):
        # The existing v6 text position operands are signed script words.
        if any(type(n) is not int or not -32768 <= n <= 32767 for n in (self.x, self.y)):
            raise ValueError("Für die feste Position des Sprechtexts zwei ganzzahlige SCUMM-Koordinaten wählen.")
        if self.clip_right is not None and (type(self.clip_right) is not int or
                                            not -32768 <= self.clip_right <= 32767):
            raise ValueError("Die rechte Textgrenze muss ein ganzer, vorzeichenbehafteter SCUMM-Wert sein.")
        if self.alignment not in ("left", "center"):
            raise ValueError("Den Sprechtext linksbündig oder zentriert ausrichten.")

    @classmethod
    def from_form(cls, x, y, alignment, clip_right=None):
        if alignment not in ("left", "center"):
            return None
        values = tuple(int(v) if type(v) is float and v.is_integer() else v for v in (x, y))
        return cls(*values, alignment, clip_right)


def start_positioned_speech(placement, actor, encoded, indent, *, thought=False):
    """Start a line without changing the caller's action and animation order."""
    begin = f"actorPrintBegin({actor});" if actor is not None else "egoPrintBegin();"
    commands = [
        begin, f"actorPrintAt({placement.x},{placement.y});",
        "actorPrintCenter();" if placement.alignment == "center" else "actorPrintLeft();",
        *([f"actorPrintClipped({placement.clip_right});"] if placement.clip_right is not None else []),
        *(["actorPrintMumble();"] if thought else []),
        f"actorPrint({encoded});",
    ]
    return "".join(indent + command + "\n" for command in commands)


def emit_positioned_speech(placement, actor, encoded, indent, *, thought=False):
    """Use the native speaker channel, including any compiler-owned voice tag."""
    return (start_positioned_speech(placement, actor, encoded, indent, thought=thought)
            + f"{indent}waitForMessage();\n{indent}egoPrintBegin();\n")

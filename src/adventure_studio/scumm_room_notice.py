"""The nonmodal SCUMM v6 print channel does not impersonate a speaker."""
from dataclasses import dataclass


ROOM_NOTICE_KIND = "Raummeldung anzeigen"
# Stock v6 actorTalk passes its 512-byte charset buffer to the conversion
# routine, which needs a terminator. This is bytes after SCUMM encoding.
NOTICE_BYTES = 511


@dataclass(frozen=True)
class RoomNoticeStep:
    text: str
    x: int | None = None
    y: int | None = None

    def __post_init__(self):
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Eine Raummeldung braucht sichtbaren Text.")
        if any(char != "\n" and (ord(char) < 32 or 127 <= ord(char) <= 159) for char in self.text):
            raise ValueError("Die Raummeldung enthält ein nicht unterstütztes Steuerzeichen.")
        if len(self.text) + self.text.count("\n") > NOTICE_BYTES:
            raise ValueError(f"Die Raummeldung belegt mehr als {NOTICE_BYTES} SCUMM-Textbytes.")
        if (self.x is None) != (self.y is None):
            raise ValueError("Für eine eigene Position beide Koordinaten angeben.")
        if self.x is not None and any(type(value) is not int or not -32768 <= value <= 32767
                                      for value in (self.x, self.y)):
            raise ValueError("Die Position muss als vorzeichenbehafteter SCUMM-Wert darstellbar sein.")


def room_notice_literal(text, byte_for=None):
    """Quote ordinary author text without permitting compiler substitutions."""
    result = []
    size = 0
    for char in text:
        if char == "\n":
            result.append(r"\n")
            size += 2
            continue
        value = byte_for(char) if byte_for is not None else ord(char) if char.isascii() else None
        if type(value) is not int or not 32 <= value < 255 or value == 127:
            raise ValueError(f"Für {char!r} ist kein SCUMM-Schriftzeichen verfügbar.")
        if value in (34, 92):
            result.append("\\" + chr(value))
        elif value == 37:
            result.append("%%")
        elif value >= 128:
            result.append(f"\\x{value:02x}")
        else:
            result.append(chr(value))
        size += 1
    if size > NOTICE_BYTES:
        raise ValueError(f"Die Raummeldung belegt mehr als {NOTICE_BYTES} SCUMM-Textbytes.")
    return '"' + "".join(result) + '"'


def emit_room_notice(step, indent, byte_for=None):
    """Use a temporary non-Actor text slot and restore its default afterward."""
    commands = ["printBegin();"]
    if step.x is not None:
        commands += [f"printAt({step.x},{step.y});", "printLeft();"]
    commands += [f"print({room_notice_literal(step.text, byte_for)});", "waitForMessage();", "printBegin();"]
    return "".join(indent + command + "\n" for command in commands)

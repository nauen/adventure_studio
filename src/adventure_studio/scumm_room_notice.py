"""Speakerless SCUMM v6 text in the message or direct drawing channel."""
from dataclasses import dataclass


ROOM_NOTICE_KIND = "Raummeldung anzeigen"
RASTER_TEXT_KIND = "Bildtext zeichnen"
ROOM_NOTICE_KINDS = {ROOM_NOTICE_KIND: "notice", RASTER_TEXT_KIND: "raster"}
# Stock v6 actorTalk passes its 512-byte charset buffer to the conversion
# routine, which needs a terminator. This is bytes after SCUMM encoding.
NOTICE_BYTES = 511
# Stock v6 drawString uses a distinct 270-byte conversion buffer.
RASTER_BYTES = 269
TEXT_LIMITS = {"notice": NOTICE_BYTES, "raster": RASTER_BYTES}


@dataclass(frozen=True)
class RoomNoticeStep:
    text: str
    x: int | None = None
    y: int | None = None
    presentation: str = "notice"

    @property
    def action_kind(self):
        return RASTER_TEXT_KIND if self.presentation == "raster" else ROOM_NOTICE_KIND

    def __post_init__(self):
        if not isinstance(self.presentation, str) or self.presentation not in TEXT_LIMITS:
            raise ValueError("Unbekannte Textausgabe.")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Eine Raummeldung braucht sichtbaren Text.")
        if any(char != "\n" and (ord(char) < 32 or 127 <= ord(char) <= 159) for char in self.text):
            raise ValueError("Die Raummeldung enthält ein nicht unterstütztes Steuerzeichen.")
        limit = TEXT_LIMITS[self.presentation]
        if len(self.text) + self.text.count("\n") > limit:
            raise ValueError(f"Der Text belegt mehr als {limit} SCUMM-Textbytes.")
        if (self.x is None) != (self.y is None):
            raise ValueError("Für eine eigene Position beide Koordinaten angeben.")
        if self.x is not None and any(type(value) is not int or not -32768 <= value <= 32767
                                      for value in (self.x, self.y)):
            raise ValueError("Die Position muss als vorzeichenbehafteter SCUMM-Wert darstellbar sein.")


def room_notice_literal(text, byte_for=None, *, limit=NOTICE_BYTES):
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
    if size > limit:
        raise ValueError(f"Der Text belegt mehr als {limit} SCUMM-Textbytes.")
    return '"' + "".join(result) + '"'


def emit_room_notice(step, indent, byte_for=None):
    """Draw directly, or use the independent actorless message slot."""
    raster = step.presentation == "raster"
    channel = "cursorPrint" if raster else "print"
    commands = [f"{channel}Begin();"]
    if step.x is not None:
        commands += [f"{channel}At({step.x},{step.y});", f"{channel}Left();"]
    literal = room_notice_literal(step.text, byte_for, limit=TEXT_LIMITS[step.presentation])
    commands.append(f"{channel}({literal});")
    if not raster:
        commands += ["waitForMessage();", "printBegin();"]
    return "".join(indent + command + "\n" for command in commands)

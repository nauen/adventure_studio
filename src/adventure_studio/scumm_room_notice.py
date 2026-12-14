"""Speakerless SCUMM v6 text in the message or direct drawing channel."""
from dataclasses import dataclass
import re


ROOM_NOTICE_KIND = "Raummeldung anzeigen"
SHARED_TEXT_LAYOUT_KIND = "Gemeinsame Textvorgabe setzen"
RASTER_TEXT_LAYOUT_KIND = "Bildtextvorgabe setzen"
RASTER_TEXT_KIND = "Bildtext zeichnen"
MODAL_TEXT_KIND = "Bestätigung anzeigen"
DEBUG_CHECKPOINT_KIND = "Testmarke protokollieren"
POSITIONLESS_NOTICE_KINDS = (MODAL_TEXT_KIND, DEBUG_CHECKPOINT_KIND)
TEXT_DEFAULT_KINDS = (SHARED_TEXT_LAYOUT_KIND, RASTER_TEXT_LAYOUT_KIND)
TEXT_DEFAULT_MODES = ("shared-layout", "raster-layout")
ROOM_TEXT_LAYOUT_KINDS = (ROOM_NOTICE_KIND, RASTER_TEXT_KIND, *TEXT_DEFAULT_KINDS)
ROOM_NOTICE_KINDS = {ROOM_NOTICE_KIND: "notice", SHARED_TEXT_LAYOUT_KIND: "shared-layout", RASTER_TEXT_KIND: "raster",
                     RASTER_TEXT_LAYOUT_KIND: "raster-layout",
                     MODAL_TEXT_KIND: "modal", DEBUG_CHECKPOINT_KIND: "debug"}
# Stock v6 actorTalk passes its 512-byte charset buffer to the conversion
# routine, which needs a terminator. This is bytes after SCUMM encoding.
NOTICE_BYTES = 511
LIVE_NAME_PLACEHOLDERS = {"verb-name": "v", "object-name": "n", "actor-name": "n"}
INT32_DECIMAL_BYTES = 11  # -2147483648, the largest possible v6 variable expansion
# Stock v6 drawString uses a distinct 270-byte conversion buffer.
RASTER_BYTES = 269
# Stock v6 showMessageDialog has a 500-byte input buffer, including NUL.
MODAL_BYTES = 499
# Stock v6 debugMessage also consumes a 500-byte input buffer (including NUL).
DEBUG_BYTES = 499
TEXT_LIMITS = {"notice": NOTICE_BYTES, "raster": RASTER_BYTES, "modal": MODAL_BYTES, "debug": DEBUG_BYTES}


@dataclass(frozen=True)
class NoticePart:
    """An author-entered text fragment or a selected named game value."""
    kind: str
    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise ValueError("Ein Meldungsbaustein braucht Text oder einen vorhandenen Spielwert.")
        if self.kind == "text":
            if not self.value or any(c != "\n" and (ord(c) < 32 or 127 <= ord(c) <= 159) for c in self.value):
                raise ValueError("Ein Textbaustein braucht Text ohne unzulässige Steuerzeichen.")
        elif self.kind == "number":
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.value) is None:
                raise ValueError("Bitte einen benannten Zahlenwert wählen.")
        elif self.kind == "caption":
            from .scumm_live_caption import caption_variable_symbol
            caption_variable_symbol(self.value)
        elif self.kind in LIVE_NAME_PLACEHOLDERS:
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.value) is None:
                raise ValueError("Bitte eine vorhandene Figur, ein Objekt oder eine Textaktion wählen.")
        else:
            raise ValueError("Unbekannter Baustein für Raummeldungen.")

    def worst_case_bytes(self, live_name_bound=None):
        if self.kind in LIVE_NAME_PLACEHOLDERS:
            # The project computes this from all labels that can be active,
            # including renames and localization, not a per-part quota.
            return 0 if live_name_bound is None else live_name_bound(self)
        if self.kind == "text":
            return len(self.value) + self.value.count("\n")
        return INT32_DECIMAL_BYTES if self.kind == "number" else RASTER_BYTES

    def scummc_content(self, byte_for=None, live_name_slot=None):
        if self.kind in LIVE_NAME_PLACEHOLDERS:
            if live_name_slot is None:
                raise ValueError("Der aktuelle Name braucht einen geprüften nativen Verweis.")
            return f"%{LIVE_NAME_PLACEHOLDERS[self.kind]}{{{live_name_slot}}}"
        if self.kind == "number":
            from .scumm_project import game_variable_symbol
            return f"%i{{{game_variable_symbol(self.value)}}}"
        if self.kind == "caption":
            from .scumm_live_caption import caption_variable_symbol
            return f"%s{{{caption_variable_symbol(self.value)}}}"
        return room_notice_literal(self.value, byte_for)[1:-1]


@dataclass(frozen=True)
class RoomNoticeStep:
    text: str
    x: int | None = None
    y: int | None = None
    presentation: str = "notice"
    alignment: str | None = None
    clip_right: int | None = None
    value_name: str | None = None
    suffix: str = ""
    imprint: bool = True
    color_index: int | None = None
    response_name: str | None = None
    caption_name: str | None = None
    parts: tuple[NoticePart, ...] = ()

    @property
    def action_kind(self):
        return next(kind for kind, value in ROOM_NOTICE_KINDS.items() if value == self.presentation)

    def text_literals(self):
        if self.parts:
            return tuple(part.value for part in self.parts if part.kind == "text")
        return (self.text, self.suffix)

    def number_references(self):
        return tuple(name for name in (self.value_name, self.response_name) if name is not None) + tuple(
            part.value for part in self.parts if part.kind == "number")

    def caption_references(self):
        return (() if self.caption_name is None else (self.caption_name,)) + tuple(
            part.value for part in self.parts if part.kind == "caption")

    def live_name_references(self):
        return tuple(dict.fromkeys(part for part in self.parts if part.kind in LIVE_NAME_PLACEHOLDERS))

    def check_parts_budget(self, live_name_bound=None):
        if sum(part.worst_case_bytes(live_name_bound) for part in self.parts) > NOTICE_BYTES:
            raise ValueError(f"Die Meldung kann mehr als {NOTICE_BYTES} SCUMM-Textbytes belegen.")

    def __post_init__(self):
        if not isinstance(self.parts, tuple) or any(not isinstance(part, NoticePart) for part in self.parts):
            raise ValueError("Die Raummeldung braucht geordnete Meldungsbausteine.")
        if self.parts:
            if self.presentation != "notice" or any((self.text, self.value_name, self.caption_name, self.suffix)):
                raise ValueError("Zusammengesetzte Raummeldungen verwenden nur ihre Meldungsbausteine.")
            if not any(part.kind != "text" or part.value.strip() for part in self.parts):
                raise ValueError("Die Aktion braucht Text oder einen Spielwert.")
            self.check_parts_budget()
        if not isinstance(self.presentation, str) or self.presentation not in ROOM_NOTICE_KINDS.values():
            raise ValueError("Unbekannte Textausgabe.")
        if type(self.imprint) is not bool or (not self.imprint and self.presentation != "raster"):
            raise ValueError("Nur Bildtext kann ohne Einprägung angezeigt werden.")
        if self.response_name is not None and (self.presentation != "modal"
                or not isinstance(self.response_name, str)
                or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.response_name) is None):
            raise ValueError("Für die Bestätigung bitte einen gültigen Namen für den Antwortwert wählen.")
        live = self.value_name is not None
        caption = self.caption_name is not None
        if caption:
            from .scumm_live_caption import caption_variable_symbol

            if live or self.presentation != "notice":
                raise ValueError("Ein Textwert kann nur allein in einer Raummeldung verwendet werden.")
            caption_variable_symbol(self.caption_name)
        if live and (self.presentation != "notice" or not isinstance(self.value_name, str)
                     or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.value_name) is None):
            raise ValueError("Wähle eine Spielvariable für den Text der Raummeldung.")
        if self.presentation in TEXT_DEFAULT_MODES:
            if self.text != "" or self.x is None or self.y is None or self.alignment not in ("left", "center"):
                raise ValueError("Für die Textvorgabe beide Koordinaten und die Ausrichtung angeben.")
        if not isinstance(self.suffix, str) or (self.suffix and not (live or caption)):
            raise ValueError("Text danach braucht einen ausgewählten Wert.")
        if not isinstance(self.text, str) or (not self.text.strip() and not (live or caption or self.parts)
                                             and self.presentation not in TEXT_DEFAULT_MODES):
            raise ValueError("Die Aktion braucht einen Text.")
        text = self.text + self.suffix
        if any(char != "\n" and (ord(char) < 32 or 127 <= ord(char) <= 159) for char in text):
            raise ValueError("Die Raummeldung enthält ein nicht unterstütztes Steuerzeichen.")
        limit = TEXT_LIMITS.get(self.presentation, 0)
        modal = self.presentation == "modal"
        controls = text.count("%") if modal else text.count("\n")
        inserted = INT32_DECIMAL_BYTES if live else RASTER_BYTES if caption else 0
        if len(text) + controls + inserted > limit:
            raise ValueError(f"Der Text belegt mehr als {limit} SCUMM-Textbytes.")
        if modal and (self.x is not None or self.y is not None):
            raise ValueError("Die Position des Bestätigungsfensters legt das Spiel fest.")
        if self.presentation == "debug" and (self.x is not None or self.y is not None):
            raise ValueError("Die Testmarke braucht keine Position.")
        if self.presentation not in ("notice", "raster", *TEXT_DEFAULT_MODES) and (self.alignment is not None or self.color_index is not None):
            raise ValueError("Diese Textausgabe verwendet hier keine Ausrichtung oder Textfarbe.")
        if self.presentation not in ("notice", "raster", *TEXT_DEFAULT_MODES) and self.clip_right is not None:
            raise ValueError("Diese Textausgabe verwendet hier keine rechte Grenze.")
        if self.alignment not in (None, "left", "center"):
            raise ValueError("Text bitte linksbündig oder zentriert ausrichten.")
        if self.color_index is not None and (type(self.color_index) is not int or not 0 <= self.color_index <= 255):
            raise ValueError("Die Textfarbe benötigt einen vorhandenen Palettenplatz zwischen 0 und 255.")
        if self.clip_right is not None and (type(self.clip_right) is not int or
                                            not -32768 <= self.clip_right <= 32767):
            raise ValueError("Die rechte Textgrenze muss ein ganzer, vorzeichenbehafteter SCUMM-Wert sein.")
        if (self.x is None) != (self.y is None):
            raise ValueError("Für eine eigene Position beide Koordinaten angeben.")
        if self.x is not None and any(type(value) is not int or not -32768 <= value <= 32767
                                      for value in (self.x, self.y)):
            raise ValueError("Die Position muss als vorzeichenbehafteter SCUMM-Wert darstellbar sein.")


def room_notice_literal(text, byte_for=None, *, limit=NOTICE_BYTES, formatted_banner=False):
    """Quote ordinary author text without permitting compiler substitutions."""
    result = []
    size = 0
    for char in text:
        if char == "\n":
            result.append(r"\x0a" if formatted_banner else r"\n")
            size += 1 if formatted_banner else 2
            continue
        value = byte_for(char) if byte_for is not None else ord(char) if char.isascii() else None
        if type(value) is not int or not 32 <= value < 255 or value == 127:
            raise ValueError(f"Für {char!r} ist kein SCUMM-Schriftzeichen verfügbar.")
        if value in (34, 92):
            result.append("\\" + chr(value))
        elif value == 37:
            # ScummC first decodes %% to a literal percent. The original
            # game's banner then formats that string a second time.
            result.append("%%%%" if formatted_banner else "%%")
            size += formatted_banner
        elif value >= 128:
            result.append(f"\\x{value:02x}")
        else:
            result.append(chr(value))
        size += 1
    if size > limit:
        raise ValueError(f"Der Text belegt mehr als {limit} SCUMM-Textbytes.")
    return '"' + "".join(result) + '"'


def _modal_banner(step, byte_for, palette):
    if not palette or len(set(palette)) < 2:
        raise ValueError("Eine Bestätigung braucht zwei unterscheidbare Farben in der Raumpalette.")
    # Use the authored palette. The original v6 GUI reads slots 25–30 of
    # VAR_GUI_COLORS; the upstream sample leaves its banner colors unset.
    def brightness(index):
        color = palette[index]
        return (sum(value * weight for value, weight in zip(color, (299, 587, 114))), color)

    fg = max(range(len(palette)), key=brightness)
    bg = min(range(len(palette)), key=brightness)
    literal = room_notice_literal(step.text, byte_for, limit=MODAL_BYTES, formatted_banner=True)
    commands = ["if (VAR_GUI_COLORS == 0) dimInt(VAR_GUI_COLORS,49);",
                f"VAR_GUI_COLORS[25] = {fg};", f"VAR_GUI_COLORS[26] = {bg};",
                *[f"VAR_GUI_COLORS[{slot}] = {bg};" for slot in range(27, 31)],
                "sysPrintBegin();", f"sysPrint({literal});"]
    if step.response_name is not None:
        from .scumm_project import game_variable_symbol
        commands.append(f"{game_variable_symbol(step.response_name)} = VAR_KEYPRESS;")
    return commands


def notice_name_slot(index):
    """Compiler-private slots are reused per immediate, non-yielding print."""
    return f"ASNoticeNameOperand_{index}"


def emit_room_notice(step, indent, byte_for=None, *, palette=None, value_symbol=None, live_name=None):
    """Emit the selected speakerless channel."""
    if step.presentation == "modal":
        return "".join(indent + command + "\n" for command in _modal_banner(step, byte_for, palette))
    channel = {"raster": "cursorPrint", "debug": "dbgPrint", "notice": "print",
               "shared-layout": "print", "raster-layout": "cursorPrint"}[step.presentation]
    commands = [f"{channel}Begin();"]
    if step.x is not None:
        commands.append(f"{channel}At({step.x},{step.y});")
    if step.alignment == "center":
        commands.append(f"{channel}Center();")
    elif step.x is not None or step.alignment == "left":
        commands.append(f"{channel}Left();")
    if step.clip_right is not None:
        commands.append(f"{channel}Clipped({step.clip_right});")
    if step.color_index is not None:
        commands.append(f"{channel}Color({step.color_index});")
    if step.presentation in TEXT_DEFAULT_MODES:
        # End saves the selected native channel, without drawing or waiting.
        commands.append(f"{channel}End();")
        return "".join(indent + command + "\n" for command in commands)
    literal = room_notice_literal(step.text, byte_for, limit=TEXT_LIMITS[step.presentation])
    if step.parts:
        slots = {part: notice_name_slot(index) for index, part in enumerate(step.live_name_references())}
        if slots:
            if live_name is None:
                raise ValueError("Der aktuelle Name braucht einen geprüften nativen Verweis.")
            resolved = {part: live_name(part) for part in slots}
            step.check_parts_budget(lambda part: resolved[part][1])
            commands.extend(f"{slot} = {resolved[part][0]};" for part, slot in slots.items())
        literal = '"' + "".join(part.scummc_content(byte_for, slots.get(part)) for part in step.parts) + '"'
    elif step.value_name is not None:
        if value_symbol != "ASGameVar_" + step.value_name:
            raise ValueError("Die Raummeldung benötigt ein gültiges Spielvariablensymbol.")
        suffix = room_notice_literal(step.suffix, byte_for)
        literal = literal[:-1] + f"%i{{{value_symbol}}}" + suffix[1:]
    elif step.caption_name is not None:
        from .scumm_live_caption import caption_variable_symbol

        suffix = room_notice_literal(step.suffix, byte_for)
        literal = literal[:-1] + f"%s{{{caption_variable_symbol(step.caption_name)}}}" + suffix[1:]
    if not step.imprint:
        commands.append("cursorPrintMumble();")
    commands.append(f"{channel}({literal});")
    if step.presentation == "notice":
        commands += ["waitForMessage();", "printBegin();"]
    return "".join(indent + command + "\n" for command in commands)

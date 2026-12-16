"""Typed operations for a native saved text used as an action caption."""

from dataclasses import dataclass
import re

from .scumm_glyph_code_copy import CAPTION_COPY_KIND, CopyGlyphCodeStep
from .scumm_room_notice import RASTER_BYTES, room_notice_literal

CAPTION_SET_KIND = "Textwert setzen"
CAPTION_CLEAR_KIND = "Textwert leeren"
CAPTION_APPLY_KIND = "Spielaktion mit einem Textwert beschriften"
CAPTION_ACTIONS = (CAPTION_SET_KIND, CAPTION_COPY_KIND, CAPTION_CLEAR_KIND, CAPTION_APPLY_KIND)


def caption_variable_symbol(name: str) -> str:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("Textwert braucht einen Namen aus Buchstaben, Ziffern oder Unterstrichen.")
    symbol = "ASCaption_" + name
    # limit: native: ScummC scc_roobj.c:scc_write_sym stores the ASCII name length in one byte.
    if len(symbol) > 255:
        raise ValueError("Der Name des Textwerts ist für den SCUMM-Export zu lang (höchstens 245 Zeichen).")
    return symbol


@dataclass(frozen=True)
class SetCaptionValueStep:
    name: str
    text: str

    def __post_init__(self):
        caption_variable_symbol(self.name)
        if not isinstance(self.text, str):
            raise ValueError("Für die Spielaktion einen Text eingeben.")
        if any(c != "\n" and (ord(c) < 32 or 127 <= ord(c) <= 159) for c in self.text):
            raise ValueError("Der Textwert enthält ein nicht unterstütztes Steuerzeichen.")
        if len(self.text) + self.text.count("\n") > RASTER_BYTES:
            raise ValueError(f"Der Text belegt mehr als {RASTER_BYTES} SCUMM-Textbytes.")

    def scummc(self, byte_for=None) -> str:
        # The limit here is the original verb renderer's conversion buffer
        # (drawString slot 4), not the general native string-array capacity.
        literal = room_notice_literal(self.text, byte_for, limit=RASTER_BYTES)
        return f"{caption_variable_symbol(self.name)} = {literal};"


@dataclass(frozen=True)
class ClearCaptionValueStep:
    name: str

    def __post_init__(self):
        caption_variable_symbol(self.name)

    def scummc(self) -> str:
        return f"undim({caption_variable_symbol(self.name)});"


@dataclass(frozen=True)
class ApplyCaptionValueStep:
    verb: str
    name: str

    def __post_init__(self):
        caption_variable_symbol(self.name)
        if not isinstance(self.verb, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.verb):
            raise ValueError("Eine vorhandene Spielaktion wählen.")

    def scummc(self, graphic: bool = False) -> tuple[str, ...]:
        caption = f"ASCaption{self.verb}" if graphic else self.verb
        return (f"setCurrentVerb({caption});",
                f"setVerbNameString({caption_variable_symbol(self.name)});",
                *((f"setCurrentVerb({self.verb});",) if graphic else ()),
                "redrawVerb();")


CAPTION_STEP_TYPES = (SetCaptionValueStep, CopyGlyphCodeStep, ClearCaptionValueStep, ApplyCaptionValueStep)


def caption_value_names(document):
    return tuple(sorted({step.name for seq in document.interaction_sequences for step in seq.steps
                         if isinstance(step, CAPTION_STEP_TYPES)}))

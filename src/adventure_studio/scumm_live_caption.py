"""Typed operations for a native saved text used as an action caption."""

from dataclasses import dataclass
import re

from .scumm_room_notice import RASTER_BYTES, room_notice_literal


def caption_variable_symbol(name: str) -> str:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", name):
        raise ValueError("Textwert braucht einen eindeutigen Namen mit Buchstaben oder Ziffern.")
    return "ASCaption_" + name


@dataclass(frozen=True)
class SetCaptionValueStep:
    name: str
    text: str

    def scummc(self, byte_for=None) -> str:
        # The limit here is the original verb renderer's conversion buffer
        # (drawString slot 4), not the general native string-array capacity.
        if not isinstance(self.text, str):
            raise ValueError("Für die Spielaktion einen Text eingeben.")
        literal = room_notice_literal(self.text, byte_for, limit=RASTER_BYTES)
        return f"{caption_variable_symbol(self.name)} = {literal};"


@dataclass(frozen=True)
class ClearCaptionValueStep:
    name: str

    def scummc(self) -> str:
        return f"undim({caption_variable_symbol(self.name)});"


@dataclass(frozen=True)
class ApplyCaptionValueStep:
    verb: str
    name: str

    def scummc(self) -> tuple[str, str, str]:
        if not isinstance(self.verb, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.verb):
            raise ValueError("Eine vorhandene Spielaktion wählen.")
        return (f"setCurrentVerb({self.verb});",
                f"setVerbNameString({caption_variable_symbol(self.name)});", "redrawVerb();")

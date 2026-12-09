"""Smooth native v6 changes between authored named room palettes."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

from .scumm_room_palette_sets import room_palette_set_index

ROOM_PALETTE_TRANSITION_KIND = "Raumpalette überblenden"
# Road's regular v6 clock updates the display in two 60-Hz ticks.
PALETTE_FRAME_RATE = 30


def palette_transition_frames(seconds):
    if type(seconds) not in (int, float) or not isfinite(seconds):
        raise ValueError("Die Überblendung braucht eine Dauer in Sekunden.")
    frames = int((Decimal(str(seconds)) * PALETTE_FRAME_RATE).to_integral_value(rounding=ROUND_HALF_UP))
    if not 1 <= frames <= 65535:
        raise ValueError("Die Dauer muss in 1 bis 65535 Spielbilder passen.")
    return frames


@dataclass(frozen=True)
class RoomPaletteTransition:
    name: str | None
    first: int
    last: int
    frames: int

    def __post_init__(self):
        if self.name is not None and (not isinstance(self.name, str) or not self.name.strip()):
            raise ValueError("Bitte einen Palettensatz oder die Grundpalette wählen.")
        # Classic v6 stores the exclusive upper bound in a byte.
        if (type(self.first) is not int or type(self.last) is not int
                or not 0 <= self.first <= self.last <= 254):
            raise ValueError("Die Überblendung benötigt einen Farbbereich zwischen 0 und 254.")
        if type(self.frames) is not int or not 1 <= self.frames <= 65535:
            raise ValueError("Die Dauer muss in 1 bis 65535 Spielbilder passen.")

    @property
    def seconds(self):
        return round(self.frames / PALETTE_FRAME_RATE, 2)

    def scummc(self, variants, *, settle=False):
        target = room_palette_set_index(self.name, variants)
        frames = 1 if settle else self.frames
        # The VM stack can represent the complete native counter range;
        # individual immediate words from ScummC are signed.
        duration = str(frames) if frames <= 32767 else f"{frames // 2} * 2 + {frames % 2}"
        return f"roomPalManipulate({target},{self.first},{self.last + 1},{duration});"

    def settle_commands(self, variants):
        # There is one native palette interpolation buffer, not a queue.
        # Give it a display tick before replaying the next Escape effect.
        return self.scummc(variants, settle=True), "breakScript();"

"""One native v6 draw of a placed room object, in strips when moved."""
from dataclasses import dataclass
import re


STAMP_ROOM_OBJECT = "Objekt platzieren und sofort zeichnen"


@dataclass(frozen=True)
class StampRoomObjectStep:
    hotspot_id: str
    state: int
    position: tuple[int, int] | None = None

    def __post_init__(self):
        if not isinstance(self.hotspot_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.hotspot_id):
            raise ValueError("Bitte ein vorhandenes Objekt im Raum wählen.")
        if type(self.state) is not int or not 0 <= self.state <= 255:
            raise ValueError("Bitte einen darstellbaren Bildzustand für das Objekt wählen.")
        if self.position is not None and (
            not isinstance(self.position, tuple) or len(self.position) != 2 or any(
                type(value) is not int or not 0 <= value <= 32760 or value % 8
                for value in self.position
            )
        ):
            raise ValueError("Die native Zeichenposition liegt auf dem Acht-Pixel-Raster.")

    @property
    def rendered_state(self):
        # The classic v6 interpreter treats a zero stamp state as its first image.
        return self.state or 1

    def scummc(self):
        x, y = (-1, 0) if self.position is None else tuple(value // 8 for value in self.position)
        return f"stampObject({self.hotspot_id},{x},{y},{self.state});"

"""Classic palette mapping used by shadow pixels, not the normal room wash."""
from dataclasses import dataclass

import re

ROOM_SHADOW_KIND = "Schattenfarben im Raum einstellen"
SHADOW_SOURCE_UNCHANGED = object()


def shadow_source_from_fields(first, last):
    values = tuple((value or "").strip() for value in (first, last))
    if values == ("", ""):
        return None
    if not all(re.fullmatch(r"[0-9]+", value) for value in values):
        raise ValueError("Für betroffene Palettenplätze beide Grenzen angeben oder beide leer lassen.")
    window = tuple(map(int, values))
    if not 0 <= window[0] <= window[1] < 256:
        raise ValueError("Die betroffenen Palettenplätze müssen von 0 bis 255 aufsteigend sein.")
    return window


@dataclass(frozen=True)
class RoomShadowStep:
    red: int
    green: int
    blue: int
    first_color: int
    last_color: int
    source_window: tuple[int, int] | None = None

    def __post_init__(self):
        if any(type(n) is not int or not 0 <= n <= 32767 for n in (self.red, self.green, self.blue)):
            raise ValueError("Für die Schattenfarbe ganze Rot-, Grün- und Blaufaktoren wählen.")
        if (type(self.first_color) is not int or type(self.last_color) is not int
                or not 0 <= self.first_color <= self.last_color < 256):
            raise ValueError("Für die Schattenfarbe einen gültigen Bereich der Raumpalette wählen.")
        if self.source_window is not None and (
            not isinstance(self.source_window, tuple) or len(self.source_window) != 2 or any(
                type(n) is not int for n in self.source_window
            ) or not 0 <= self.source_window[0] <= self.source_window[1] < 256
        ):
            raise ValueError("Der Quellbereich der Schattentabelle braucht gültige Palettenplätze.")

    def scummc(self):
        factors = f"{self.red},{self.green},{self.blue}"
        colors = f"{self.first_color},{self.last_color}"
        if self.source_window is None:
            return f"setRoomShadow({factors},{colors});"
        first, last = self.source_window
        # The UI last entry is inclusive. Native kernel 112 uses a
        # half-open source range but an inclusive comparison range.
        return f"shiftShadowPalette({colors},{factors},{first},{last+1});"


ACTOR_SHADOW_ON_KIND = "Figur als Schatten zeichnen"
ACTOR_SHADOW_OFF_KIND = "Figur normal zeichnen"


@dataclass(frozen=True)
class ActorShadowStep:
    actor_id: str
    enabled: bool

    def __post_init__(self):
        if (not isinstance(self.actor_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor_id)
                or type(self.enabled) is not bool):
            raise ValueError("Bitte eine Figur und eine Darstellungsart wählen.")

    def scummc(self):
        # The classic costume renderer uses bit 0x20 for every opaque
        # pixel of this actor rather than just the dedicated shadow ink.
        return (f"setCurrentActor({self.actor_id});", f"setActorShadowMode({32 if self.enabled else 0});")

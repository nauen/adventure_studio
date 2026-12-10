"""Names for focused-game keys accepted by the classic v6 key-state reader."""

from dataclasses import dataclass
import string


HELD_KEY_ACTION = "Gehaltene Spieltaste als Spielwert speichern"

# The stock v6 function uses a handful of legacy aliases for navigation.
# Remaining ordinary printable codes use the actual ASCII event value.
HELD_KEY_NAMES = {
    **{f"{ch.upper()} (klein)": ord(ch) for ch in string.ascii_lowercase},
    **{f"{ch} (groß)": ord(ch) for ch in string.ascii_uppercase},
    **{ch: ord(ch) for ch in string.digits + string.punctuation},
    "Leertaste": 32, "Tab": 9, "Eingabe": 13, "Rücktaste": 8, "Escape": 27,
    **{f"F{i}": 314 + i for i in range(1, 13)},
    "Einfügen / Nummernblock 7": 0x147,
    "Pfeil hoch / 8": 0x148,
    "Bild hoch / Nummernblock 9": 0x149,
    "Pfeil links / 4": 0x14B,
    "Pfeil rechts / 6": 0x14D,
    "Ende / Nummernblock 1": 0x14F,
    "Pfeil runter / 2": 0x150,
    "Bild runter / Nummernblock 3": 0x151,
}


@dataclass(frozen=True)
class HeldKeySample:
    name: str
    code: int

    def __post_init__(self):
        # Size of the pinned stock interpreter's focused-game key map.
        if type(self.code) is not int or not 0 <= self.code < 512:
            raise ValueError("Die Taste muss als nativer Spieltastencode darstellbar sein.")

    def scummc(self) -> str:
        return f"getKeyState({self.code})"

"""Small formatting and validation boundary for ScummC Classic voice resources."""

from dataclasses import dataclass
import re


_SYMBOL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_VOC_FILENAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\.voc\Z")
# Stock Classic uses uint16 _mouthSyncTimes[64], checks count + 1 < 64,
# and appends the 0xffff terminator itself after reading VCTL.
CLASSIC_V6_SYNC_MARKS = 62


def check_voice_marks(marks):
    if not isinstance(marks, tuple) or len(marks) > CLASSIC_V6_SYNC_MARKS:
        raise ValueError("Stock SCUMM v6 erlaubt bis zu 62 Mund-Timing-Marken je Sprachzeile.")
    if any(type(n) is not int or not 0 <= n < 0xFFFF for n in marks):
        raise ValueError("Mund-Timing-Marken brauchen Ticks 0 bis 65534; 65535 beendet die Liste.")
    if any(a > b for a, b in zip(marks, marks[1:])):
        raise ValueError("Mund-Timing-Marken in Zeitreihenfolge angeben.")


@dataclass(frozen=True)
class ClassicVoiceResource:
    symbol: str
    voc_filename: str
    marks: tuple[int, ...]

    def __post_init__(self):
        if not (isinstance(self.symbol, str) and _SYMBOL.fullmatch(self.symbol)
                and isinstance(self.voc_filename, str) and _VOC_FILENAME.fullmatch(self.voc_filename)):
            raise ValueError("Für die Sprachressource intern gültigen Namen und VOC-Datei wählen.")
        check_voice_marks(self.marks)

    def declaration(self) -> str:
        suffix = "".join(f", {tick}" for tick in self.marks)
        return f'voice {self.symbol} = {{ "{self.voc_filename}"{suffix} }};'

    def tag(self) -> str:
        return f"%V{{{self.symbol}}}"

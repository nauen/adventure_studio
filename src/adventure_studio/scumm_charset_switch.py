"""Switch the native defaults for subsequent foreground text."""
from dataclasses import dataclass

TEXT_CHARSET_LABELS = {
    "alternate": "Alternative Spielschrift verwenden",
    "standard": "Standard-Spielschrift verwenden",
}
TEXT_CHARSET_RELEASE_KIND = "Nicht mehr benötigte Alternativschrift freigeben"
TEXT_CHARSET_PRELOAD_KIND = "Alternative Spielschrift vorladen"
TEXT_CHARSET_COLORS_KIND = "Farben der Spielschrift zuordnen"
_SYMBOLS = {"standard": "chtest", "alternate": "ASAlternateCharset"}


@dataclass(frozen=True)
class TextCharsetStep:
    choice: str
    operation: str = "select"

    def __post_init__(self):
        if self.choice not in _SYMBOLS:
            raise ValueError("Eine bekannte Spielschrift wählen.")
        if self.operation not in ("select", "preload", "release") or (self.operation != "select" and self.choice != "alternate"):
            raise ValueError("Nur die alternative Spielschrift kann vorab geladen oder freigegeben werden.")

    def scummc(self):
        command = {"select": "initCharset", "preload": "loadCharset", "release": "nukeCharset"}[self.operation]
        return f"{command}(ResRoom::{_SYMBOLS[self.choice]});"


@dataclass(frozen=True)
class TextCharsetColorsStep:
    """Set all sixteen native ink colors for the current text charset."""

    palette_indices: tuple[int, ...]

    def __post_init__(self):
        if (type(self.palette_indices) is not tuple or len(self.palette_indices) != 16
                or any(type(index) is not int or not 0 <= index <= 255 for index in self.palette_indices)):
            raise ValueError("Genau 16 ganze Raumfarbnummern von 0 bis 255 eingeben.")

    @classmethod
    def from_text(cls, value):
        try:
            entries = tuple(int(part) for part in (value or "").split(","))
        except (AttributeError, ValueError) as error:
            raise ValueError("Die 16 Raumfarbnummern mit Kommas trennen.") from error
        return cls(entries)

    def text(self):
        return ", ".join(map(str, self.palette_indices))

    def scummc(self):
        # ScummVM consumes all 16 entries, not just the changed colors.
        return f"setCharsetColors([{self.text()}]);"


def install_charset_switch(source, header, *, alternate_filename=None):
    """Declare only requested resources; do not touch the native dialog font."""
    marker = "room ResRoom {"
    if source.count(marker) != 1 or header.count(marker) != 1 or "ASAlternateCharset" in source + header:
        raise ValueError("Die native Spielvorlage bietet keinen eindeutigen Zeichensatz-Anschlusspunkt.")
    header = header.replace(marker, marker + "\n    chset chtest;", 1)
    if alternate_filename:
        header = header.replace(marker, marker + "\n    chset ASAlternateCharset;", 1)
        source = source.replace(marker, marker + f'\n    chset ASAlternateCharset = "{alternate_filename}";', 1)
    return source, header

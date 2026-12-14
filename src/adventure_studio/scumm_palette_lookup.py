"""Look up an RGB color in the current native palette, not the project preview."""

from dataclasses import dataclass

PALETTE_LOOKUP_KIND = "Passenden Palettenplatz als Spielwert speichern"


@dataclass(frozen=True)
class SamplePaletteColorStep:
    name: str
    rgb: tuple[int, int, int]

    def __post_init__(self):
        if (not isinstance(self.rgb, tuple) or len(self.rgb) != 3
                or any(type(channel) is not int or not 0 <= channel <= 255 for channel in self.rgb)):
            raise ValueError("Für die Suche eine RGB-Farbe zwischen 0 und 255 pro Kanal wählen.")

    def scummc(self) -> str:
        # Keep approximation, quantization and priority of palette matches
        # in the stock engine. Do not copy the default authoring palette.
        r, g, b = self.rgb
        return f"getColor({r},{g},{b})"

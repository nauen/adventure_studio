"""Read one palette index from the rendered classic v6 playfield."""
from dataclasses import dataclass


PLAYFIELD_PIXEL_VALUE = "Bildschirmfarbe als Spielwert speichern"


@dataclass(frozen=True)
class SamplePlayfieldPixelStep:
    name: str
    x: int
    y: int

    def expression(self, bounds=None):
        return playfield_pixel_expression(self.x, self.y, bounds)


def playfield_pixel_expression(x, y, bounds=None):
    """Use screen coordinates, translating Y for a temporary playfield crop."""
    top, bottom = (0, 144) if bounds is None else bounds
    if (type(x) is not int or type(y) is not int
            or not 0 <= x < 320 or not top <= y < bottom):
        raise ValueError("Der Bildpunkt muss innerhalb des aktuell sichtbaren Spielfelds liegen.")
    return f"getPixel({x},{y-top})"

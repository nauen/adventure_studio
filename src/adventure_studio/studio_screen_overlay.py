"""Saved author intent and import for an image in a running scene."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import pack


SCREEN_OVERLAY_KIND = "Bild vorübergehend einblenden"
# ScummVM 2.8/2.9 bompDraw decodes into a 1024-byte line buffer. The
# classic object's clipping rectangle stores signed 16-bit coordinates.
_MAX_NATIVE_WIDTH = 1024
_MAX_NATIVE_HEIGHT = 32767


def _dimensions(width, height):
    if (type(width) is not int or type(height) is not int
            or not 1 <= width <= _MAX_NATIVE_WIDTH or not 1 <= height <= _MAX_NATIVE_HEIGHT):
        raise ValueError("Das Bild überschreitet die native v6-Overlay-Größe.")


@dataclass(frozen=True)
class ScreenOverlayStep:
    label: str
    x: int
    y: int
    seconds: int
    width: int
    height: int
    rgba: bytes

    def __post_init__(self):
        _dimensions(self.width, self.height)
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Das Bild braucht einen Namen.")
        if (type(self.x) is not int or type(self.y) is not int
                or not -32768 <= self.x <= 32767 - self.width
                or not -32768 <= self.y <= 32767 - self.height):
            raise ValueError("Die Bildposition liegt außerhalb des nativen v6-Koordinatenbereichs.")
        if type(self.seconds) is not int or not 1 <= self.seconds <= 32767:
            raise ValueError("Eine Anzeigedauer in ganzen Sekunden eingeben (1–32767).")
        if (not isinstance(self.rgba, bytes) or len(self.rgba) != 4 * self.width * self.height
                or not any(a >= 128 for a in self.rgba[3::4])):
            raise ValueError("Das Bild braucht sichtbare Pixel in gültiger Größe.")

    @property
    def symbol(self):
        # Sharing a graphic across steps must not bind their positions or durations.
        fingerprint = sha256(pack("<HH", self.width, self.height) + self.rgba).hexdigest()
        return "ASOverlay" + fingerprint[:20]


def import_screen_overlay(path, x, y, seconds):
    from PIL import Image

    try:
        with Image.open(path) as image:
            if image.format != "PNG":
                raise ValueError("Bitte ein PNG-Bild zum Einblenden wählen.")
            width, height = image.size
            _dimensions(width, height)
            rgba = image.convert("RGBA").tobytes()
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Das Bild zum Einblenden konnte nicht geöffnet werden.") from error
    return ScreenOverlayStep(Path(path).name, x, y, seconds, width, height, rgba)


def import_fullscreen_overlay(path, seconds):
    """Fit an actual original PNG to the native whole-screen shot in Studio."""
    from PIL import Image, ImageOps

    if not path:
        raise ValueError("Bitte ein Original-PNG für die Vollbildeinstellung wählen.")
    if type(seconds) not in (int,float) or int(seconds)!=seconds:
        raise ValueError("Bitte eine Anzeigedauer in ganzen Sekunden eingeben.")
    try:
        with Image.open(path,formats=["PNG"]) as source:
            if getattr(source,"n_frames",1)!=1:
                raise ValueError("Bitte ein statisches Original-PNG wählen.")
            rgba=source.convert("RGBA")
            if rgba.getchannel("A").getextrema()!=(255,255):
                raise ValueError("Eine Vollbildeinstellung benötigt ein deckendes Original-PNG.")
            image=ImageOps.fit(rgba,(320,200),method=Image.Resampling.LANCZOS)
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Das Original-PNG konnte nicht geöffnet werden.") from error
    return ScreenOverlayStep(Path(path).name,0,0,int(seconds),320,200,image.tobytes())


def overlay_indices(step, palette, cycles=()):
    """Keep opaque overlays off BOMP transparency and animated background colors."""
    animated = {index for cycle in cycles for index in range(cycle.first, cycle.last + 1)}
    candidates = [(index, rgb) for index, rgb in enumerate(palette[:255]) if index not in animated]
    if not candidates:
        raise ValueError("Die Einblendung benötigt eine Raumpalette.")

    @lru_cache(maxsize=16384)
    def slot(r, g, b):
        return min(candidates, key=lambda item: sum(
            (v - c) ** 2 for v, c in zip((r, g, b), item[1])))[0]

    return bytes(slot(r, g, b) if a >= 128 else 255
                 for r, g, b, a in zip(*(step.rgba[i::4] for i in range(4))))

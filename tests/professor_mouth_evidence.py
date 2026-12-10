"""Measure the authored mouth rectangle without confusing another costume or camera."""

from dataclasses import dataclass

from PIL import Image


MOUTH = (506,382,518,386)
SKIN_CONTROL = (506,374,518,380)
COAT_CONTROL = (498,390,538,418)
CLOSED = (213,165,123)
OPEN = (65,52,49)
COAT = (197,40,41)


@dataclass(frozen=True)
class MouthWitness:
    open_pixels: int
    closed_pixels: int
    phase: str


def _count(frame: Image.Image, region, color, tolerance=6):
    return sum(max(abs(a-b) for a,b in zip(pixel,color)) <= tolerance
               for pixel in frame.crop(region).getdata())


def measure_professor_mouth(frame: Image.Image, *, skin_control=SKIN_CONTROL) -> MouthWitness | None:
    """Reject off-anchor or occluded pixels; numeric threshold is 90% of the 48-pixel witness."""
    if frame.size != (1024,768):
        return None
    frame = frame.convert("RGB")
    skin_size = (skin_control[2] - skin_control[0]) * (skin_control[3] - skin_control[1])
    if _count(frame,skin_control,CLOSED) < round(0.94 * skin_size) or _count(frame,COAT_CONTROL,COAT) < 920:
        return None
    opened = _count(frame,MOUTH,OPEN)
    closed = _count(frame,MOUTH,CLOSED)
    if opened >= 44 and closed <= 4:
        return MouthWitness(opened,closed,"open")
    if closed >= 44 and opened <= 4:
        return MouthWitness(opened,closed,"closed")
    return None


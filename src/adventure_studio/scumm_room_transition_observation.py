"""Measure two distinct native room-transition phases using stable color regions."""
from collections import Counter


# A static band from the 2x Lighthouse viewport, excluding the native verb bar,
# the clicked object and most of Ego. Colors are measured from the real fixtures.
ROOM_BAND = (200, 195, 824, 360)
_WORKSHOP_DETAILS = ((90, 64, 57), (82, 64, 57), (49, 40, 49), (164, 133, 106))
_HARBOR_BACKGROUND = (65, 129, 189)


def _near(color, reference, tolerance=7):
    return max(abs(a - b) for a, b in zip(color, reference)) <= tolerance


def room_transition_counts(frame) -> tuple[int, int]:
    colors = Counter(frame.crop(ROOM_BAND).getdata())
    old = sum(n for rgb, n in colors.items() if any(_near(rgb, choice, 3) for choice in _WORKSHOP_DETAILS))
    incoming = sum(n for rgb, n in colors.items() if _near(rgb, _HARBOR_BACKGROUND))
    return old, incoming


def room_transition_phase(sample: tuple[int, int], old_baseline: int) -> str:
    old, incoming = sample
    if incoming >= 88000:
        return "arrived"
    if 4500 <= incoming < 88000 and old < old_baseline * 0.55:
        return "entry-partial"
    if incoming < 4500 and old_baseline * 0.12 <= old <= old_baseline * 0.86:
        return "exit-partial"
    return "other"

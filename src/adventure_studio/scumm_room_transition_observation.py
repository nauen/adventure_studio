"""Measure source, palette-index-zero fill, and destination independently."""
from collections import Counter


# Two bands from the same Lighthouse viewport. The Workshop fill happens
# to share Harbor's sky color, so sky is deliberately NOT arrival evidence.
ROOM_BAND = (200, 195, 824, 360)
HARBOR_DOCK_BAND = (200, 346, 824, 466)
_WORKSHOP_DETAILS = ((90, 64, 57), (82, 64, 57), (49, 40, 49), (164, 133, 106))
_PALETTE_ZERO = (65, 129, 189)
_HARBOR_DOCK = (32, 76, 106)


def _near(color, reference, tolerance=7):
    return max(abs(a - b) for a, b in zip(color, reference)) <= tolerance


def room_transition_counts(frame) -> tuple[int, int, int]:
    colors = Counter(frame.crop(ROOM_BAND).getdata())
    dock_colors = Counter(frame.crop(HARBOR_DOCK_BAND).getdata())
    old = sum(n for rgb, n in colors.items() if any(_near(rgb, choice, 3) for choice in _WORKSHOP_DETAILS))
    fill = sum(n for rgb, n in colors.items() if _near(rgb, _PALETTE_ZERO))
    dock = sum(n for rgb, n in dock_colors.items() if _near(rgb, _HARBOR_DOCK, 3))
    return old, fill, dock


def room_transition_phase(sample: tuple[int, int, int], old_baseline: int) -> str:
    old, fill, dock = sample
    if dock >= 48000 and old <= 1500:
        return "arrived"
    if 2500 <= dock < 48000 and old < old_baseline * 0.3:
        return "entry-partial"
    if dock < 1000 and 9000 <= fill <= 85000 and old_baseline * 0.12 <= old <= old_baseline * 0.9:
        return "exit-partial"
    return "other"


# Three stationary features (lighthouse, cloud edge, quay), away from Ego and
# the NPC. Matching only the general palette or actor can succeed mid-blend.
_HARBOR_STILL_REGIONS = ((228, 202, 331, 335), (434, 274, 476, 306), (722, 424, 764, 456))


def harbor_dialogue_backdrop_settled(frame, reference) -> bool:
    return all(frame.crop(bounds).tobytes() == reference.crop(bounds).tobytes()
               for bounds in _HARBOR_STILL_REGIONS)

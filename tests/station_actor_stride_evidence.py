"""Find the existing Station Pilot's two actual native walking poses."""

from PIL import Image

from adventure_studio.scumm_dialogue_probe import actor_color_component
from adventure_studio.scumm_station_probe import PILOT_REGION, PILOT_RGB


BOOT = (41, 44, 57)


def pose_at_center(frame: Image.Image, center: tuple[int, int]) -> str | None:
    """Reject partial/occluded boot signatures instead of guessing a frame."""
    x, y = center
    if not (26 <= x < frame.width - 26 and 0 <= y < frame.height - 28):
        return None

    def count(top, bottom):
        return sum(frame.getpixel((col, row)) == BOOT
                   for row in range(y + top, y + bottom)
                   for col in range(x - 26, x + 26))

    # The unmodified 2× native renderer shows 288 boot pixels for both
    # poses in the relevant rows. Stride lifts one above the other.
    if count(12, 28) != 288:
        return None
    signature = count(12, 16), count(24, 28)
    return {(0, 96): "Pose0", (48, 48): "Stride"}.get(signature)


def measure_pilot_pose(frame: Image.Image) -> str | None:
    pixels, center = actor_color_component(frame, PILOT_REGION, PILOT_RGB, 18)
    if pixels < 600 or center is None:
        return None
    return pose_at_center(frame, tuple(map(round, center)))

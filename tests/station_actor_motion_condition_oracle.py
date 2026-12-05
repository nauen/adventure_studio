"""Require a changed interaction at an actual native path position."""
from adventure_studio.scumm_station_probe import ACTORS


def verify_motion_condition(stages):
    if len(stages) != 3:
        raise AssertionError("Expected waiting, moving, and arrived observations.")
    start, moving, arrived = stages
    _, _, origin, destination = ACTORS["robot"]
    if not (abs(start[0] - origin) <= 5 and abs(arrived[0] - destination) <= 5
            and destination + 8 < moving[0] < origin - 8):
        raise AssertionError("The same visible robot must be observed mid-route.")
    for (_, waiting_pixels, moving_pixels), expected_moving in zip(stages, (False, True, False)):
        seen, absent = (moving_pixels, waiting_pixels) if expected_moving else (waiting_pixels, moving_pixels)
        if seen < 40 or absent >= 10:
            raise AssertionError("The resolved interaction must match the measured motion and hide the other marker.")

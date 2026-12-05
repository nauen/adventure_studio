"""A native costume transition witness for the unmodified Station 7 scene."""
from adventure_studio.scumm_station_probe import ACTORS, color_mask

TECH_REGION = (232, 300, 281, 354)
ROBOT_REGION = (740, 400, 798, 454)
ORANGE = ACTORS["technician"][0]
BLUE = ACTORS["robot"][0]


def verify_costume_transition(original, undercover, settled, restored):
    """Check original/new/still-new/original, without trusting the script."""
    for frame, expected, absent in (
        (original, ORANGE, BLUE), (undercover, BLUE, ORANGE),
        (settled, BLUE, ORANGE), (restored, ORANGE, BLUE),
    ):
        if (color_mask(frame, TECH_REGION, expected, 8).histogram()[255] < 900
                or color_mask(frame, TECH_REGION, absent, 8).histogram()[255] >= 10):
            raise AssertionError("The technician did not wear the expected costume at her position.")
        if color_mask(frame, ROBOT_REGION, BLUE, 8).histogram()[255] < 900:
            raise AssertionError("The unaffected robot was not visible.")
        if frame.crop(ROBOT_REGION).tobytes() != original.crop(ROBOT_REGION).tobytes():
            raise AssertionError("The unrelated robot changed.")

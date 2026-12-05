"""Small witness check for both axes at real, unscaled room coordinates."""


def verify_condition_observations(axis, boundary, observations):
    if axis not in ("x", "y"):
        raise ValueError("A room axis is required")
    if len(observations) != 3:
        raise AssertionError("Expected below, exactly on, and past the boundary")
    index = 0 if axis == "x" else 1
    positions = [position[index] for position, _, _ in observations]
    if not positions[0] < positions[1] == boundary < positions[2]:
        raise AssertionError("The actor's observed room position did not cross this axis")
    for (_, low_pixels, high_pixels), lower in zip(observations, (True, False, False)):
        expected, forbidden = (low_pixels, high_pixels) if lower else (high_pixels, low_pixels)
        if expected < 40 or forbidden >= 10:
            raise AssertionError("The selected branch must match the measured position")

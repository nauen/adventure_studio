"""Measure camera center from Harbor art and Ego from a different pixel signal."""
from adventure_studio.scumm_dialogue_probe import actor_color_component


def harbor_composition(viewport, frame):
    """Return (camera world X, Ego world X or None), never infer Ego from the camera."""
    camera_x = viewport.read(frame)
    if camera_x is None:
        return None
    count, point = actor_color_component(frame.convert("RGB"), (192, 385, 832, 463), (0, 0, 0), 24)
    # The unmodified Lighthouse fixture's default Ego has a dark connected
    # boot/body silhouette. Its Harbor art has no similarly sized black area
    # in the walking strip. Refuse an isolated pixel, cursor or edge speck.
    ego_x = camera_x - 160 + (point[0] - 192) / 2 if point is not None and count >= 64 else None
    return camera_x, ego_x


def bounded_target(camera_x, requested_world, *, margin=145):
    """Select an attainable intermediate click without clipping the viewport edge."""
    waypoint = max(camera_x - margin, min(requested_world, camera_x + margin))
    return waypoint, round(192 + 2 * (waypoint - camera_x + 160))

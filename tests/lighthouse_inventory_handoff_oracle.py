"""Measure the real inventory on the handoff replay frames, including native reload."""
from adventure_studio.scumm_launch import inventory_slot_marker_pixels


STAGES = (
    ("before-pickup", False),
    ("after-pickup", True),
    ("after-give", False),
    ("after-repeat-give", False),
    ("after-native-load", False),
    ("after-return", True),
    ("after-repeat-return", True),
)


def observe_inventory_handoffs(output, wire_rgb, other_markers):
    """Require one real Wire icon only where held, and preserve unrelated items.

    Each frame is captured after the room and verb interaction are confirmed.
    The same saved game is restarted by the replay, not reconstructed by this
    observer. Keep the PNGs and linked game hashes as separate evidence.
    """
    if not other_markers or wire_rgb in other_markers:
        raise ValueError("Wire needs a separate marker and existing inventory controls")
    observations = {}
    controls = None
    wire_pixels = None
    for stage, held in STAGES:
        frame = "handoff-" + stage
        wire = inventory_slot_marker_pixels(output, frame, wire_rgb)
        observed = [count for count in wire if count >= 10]
        if held:
            if len(observed) != 1 or observed[0] < 40:
                raise AssertionError(f"{stage}: expected one Wire icon, observed {wire}")
            if wire_pixels is None:
                wire_pixels = observed[0]
            elif wire_pixels != observed[0]:
                raise AssertionError(f"{stage}: Wire icon changed: {wire}")
        elif observed:
            raise AssertionError(f"{stage}: Wire must not appear in Ego's inventory: {wire}")
        measured = [inventory_slot_marker_pixels(output, frame, marker) for marker in other_markers]
        if any(sum(count >= 10 for count in slots) != 1 or max(slots) < 40 for slots in measured):
            raise AssertionError(f"{stage}: missing or duplicate unrelated inventory item: {measured}")
        totals = [sum(slots) for slots in measured]
        if controls is None:
            controls = totals
        elif totals != controls:
            raise AssertionError(f"{stage}: unrelated inventory changed: {measured}")
        observations[stage] = {"wire_slots": wire, "control_slots": measured}
    return observations

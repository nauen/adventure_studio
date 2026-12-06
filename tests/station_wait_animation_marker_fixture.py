"""One Station fixture for real marker timing and a bound that can expire."""
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, append_selected_sequence_step, set_sequence_skippable
from station_animation_marker_fixture import ACTOR, color_hex, source_project


WAIT = "Auf Animationsmarker warten"
TIMEOUT_START = (190, 132, 59)
TIMEOUT_END = (250, 48, 96)
MARKER_END = (48, 250, 240)
CASES = (("Open", 2, 10, MARKER_END, False),
         ("Pull", 2, 10, MARKER_END, True),
         ("Close", 3, 2, TIMEOUT_END, False))


def input_project():
    story, raw = parse_studio_project(source_project())
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=color_hex(TIMEOUT_START))
    return canonical_studio_project(story, raw)


def expected_project(raw):
    for verb, marker, seconds, color, skippable in CASES:
        identity = f"Service|StatusPanel|{verb}"
        raw = append_selected_sequence_step(raw, identity, WAIT, ACTOR, None, None, marker, x=seconds)
        raw = append_selected_sequence_step(raw, identity, "Raumfarbe setzen", None, None, None, 9,
                                            subtitle=color_hex(color))
        if skippable:
            raw = set_sequence_skippable(raw, identity, True)
    return raw

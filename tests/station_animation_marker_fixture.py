"""Station test input: a visible service beacon with two native COST markers."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_costume_probe import gesture_fixture
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import add_actor
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ACTOR_ANIM_CADENCE_KIND, append_sequence_step, append_selected_sequence_step,
    set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project


ACTOR = "ServiceBeacon"
PANEL = ("Service", "StatusPanel", "Close")
PANEL_ID = "|".join(PANEL)
CONDITION = f"native:actor-animation-count:{ACTOR}"
FRAME_COLORS = ((244, 224, 52), (226, 98, 107), (162, 55, 246))
NEUTRAL_COLOR = (39, 49, 62)
UPPER_BOUND_FALLBACK = (210, 170, 45)
RESULT_COLORS = ((250, 48, 96), (48, 250, 240))
VARIANTS = tuple(zip(("<", ">="), RESULT_COLORS))


def color_hex(rgb):
    return "#%02x%02x%02x" % rgb


def source_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    base = gesture_fixture()
    palette = list(base.palette)
    palette[20:23] = FRAME_COLORS
    frames = tuple(replace(frame, pixels=bytes(4 + i if 3 <= x < 13 and 3 <= y < 15 else 2
                                                for y in range(frame.height) for x in range(frame.width)))
                   for i, frame in enumerate(base.frames))
    gesture = base.animations[-1]
    commands = ("Pose0",) * 4 + ("COUNT",) + ("Pose1",) * 4 + ("COUNT", "Pose2")
    costume = replace(base, name="ServiceBeaconCostume", palette=tuple(palette), frames=frames,
                      animations=(*base.animations[:-1], replace(gesture, directions=(
                          replace(gesture.directions[0], commands=commands),))))
    raw = canonical_json(replace(doc, costumes=(*doc.costumes, costume)))
    raw = add_actor(raw, ACTOR, costume.name, "Service", 224, 120, "S", "Signalgeber")
    for verb, ticks in (("Open", 6), ("Pull", 18)):
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb,
                                   ACTOR_ANIM_CADENCE_KIND, ACTOR, None, None, ticks)
        identity = f"Service|StatusPanel|{verb}"
        raw = append_selected_sequence_step(raw, identity, "Raumfarbe setzen", None, None, None, 9,
                                            subtitle=color_hex(NEUTRAL_COLOR))
        raw = append_selected_sequence_step(raw, identity, "Actor animieren", ACTOR, "gesture", None, None)
    # Compile a representative upper-half literal too; Close at the alarm
    # will need the full native counter rather than a sign-wrapped -1.
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Close",
                               "Raumfarbe setzen", None, None, None, 9, subtitle="#20ff28")
    raw = set_sequence_condition(raw, "Service|AlarmPanel|Close", CONDITION, 65535, ">=")
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Close",
                               "Raumfarbe setzen", None, None, None, 9,
                               subtitle=color_hex(UPPER_BOUND_FALLBACK))
    return canonical_studio_project(story, raw)


def expected_marker_conditions(raw):
    for operator, rgb in VARIANTS:
        raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 9,
                                   subtitle=color_hex(rgb))
        raw = set_sequence_condition(raw, PANEL_ID, CONDITION, 2, operator)
    return parse_document(raw)

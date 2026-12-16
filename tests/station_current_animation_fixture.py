"""Existing Station beacon fixture, with two distinct named active COST slots."""
from dataclasses import replace

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, set_sequence_condition
from station_animation_marker_fixture import ACTOR, NEUTRAL_COLOR, PANEL, PANEL_ID, RESULT_COLORS, color_hex, source_project


COSTUME = "ServiceBeaconCostume"
CONDITION = f"native:actor-current-animation:{ACTOR}:{COSTUME}:gesture"


def seed():
    story, raw = parse_studio_project(source_project())
    # Keep the engine's default stand role. The explicit witness track
    # uses the same stand pictures in a separate, directly selectable slot.
    doc = parse_document(raw)
    costume = next(item for item in doc.costumes if item.name == COSTUME)
    stand = next(anim for anim in costume.animations if anim.name == "stand")
    resting = replace(costume, animations=(*costume.animations, replace(stand, name="witnessIdle", index=28)))
    raw = canonical_json(replace(doc, costumes=tuple(resting if item is costume else item for item in doc.costumes)))
    raw = replace_sequence_step(raw, "Service|StatusPanel|Pull", 2, "Actor animieren", ACTOR, "witnessIdle",
                                None, None)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "LookAt", "Raumfarbe setzen",
                               None, None, None, 9, subtitle=color_hex(NEUTRAL_COLOR))
    return story, raw


def expected(raw):
    for enabled in (0, 1):
        raw = append_sequence_step(raw, *PANEL, "Raumfarbe setzen", None, None, None, 9,
                                   subtitle=color_hex(RESULT_COLORS[enabled]))
        raw = set_sequence_condition(raw, PANEL_ID, CONDITION, enabled)
    return raw

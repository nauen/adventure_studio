"""Stop a figure in place through the existing visual action flow."""

import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from test_native_object_script_running import source_fixture


KIND = "Figur anhalten"
ROOM = "Service"
ACTOR = "SpeakerRobot"
KEY = f"{ROOM}|StatusPanel|Open"


def stop(raw, actor=ACTOR):
    return append_sequence_step(raw, ROOM, "StatusPanel", "Open", KIND, actor, None, None, None)


def exported(raw):
    doc = parse_document(raw)
    room = next(room for room in doc.rooms if room.name == ROOM)
    return inject_interaction_sequences(scummc_room_source(room), room.name,
                                        doc.interaction_sequences, doc.actors, doc.costumes,
                                        room, doc.sound_assets, inventory_rooms=doc.rooms)


class NativeStopActorTest(unittest.TestCase):
    def test_roundtrip_stops_native_motion_without_assigning_a_position(self):
        story, raw = source_fixture()
        raw = stop(raw)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_step_fields(reopened, KEY, 0)[:3], (KIND, ACTOR, None))
        native = exported(reopened)
        self.assertIn(f"if (getActorRoom({ACTOR}) == VAR_ROOM) {{", native)
        self.assertIn(f"setCurrentActor({ACTOR});\n                setActorStanding();", native)

    def test_escape_can_settle_the_stop_using_the_author_order(self):
        _, raw = source_fixture()
        raw = append_sequence_step(raw, ROOM, "StatusPanel", "Open", "Actor laufen lassen",
                                   ACTOR, None, None, None, 56, 135)
        raw = stop(raw)
        raw = set_sequence_skippable(raw, KEY, True)
        native = exported(raw)
        section = native.split("object StatusPanel {", 1)[1]
        self.assertIn("ASCommittedSteps", section)
        self.assertGreaterEqual(section.count("setActorStanding();"), 2)
        self.assertNotIn(f"putActorAt({ACTOR}, 56, 135", section)

    def test_foreign_actor_is_not_stopped(self):
        _, raw = source_fixture()
        with self.assertRaisesRegex(ValueError, "Figur.*Raum"):
            stop(raw, "SpeakerPilot")

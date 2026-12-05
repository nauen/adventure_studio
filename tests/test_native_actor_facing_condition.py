"""RED specification for ordinary interaction variants using a live cardinal facing."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_choices, set_sequence_condition


class NativeActorFacingConditionTest(unittest.TestCase):
    def test_complementary_named_directions_use_the_present_actor_live_angle(self):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        panel = ("Service", "Technician", "Close")
        identity = "|".join(panel)
        for direction, color in (("W", "#fa3060"), ("E", "#30faf0")):
            raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None, None,
                                       12, subtitle=color)
            raw = set_sequence_condition(raw, identity, f"native:actor-facing:SpeakerRobot:{direction}", 1)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(2, sum(key.startswith(identity + "|") for _, key in sequence_choices(raw)))
        room = next(room for room in doc.rooms if room.name == "Service")
        code = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room,
                                            (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        for angle in (90, 270):
            self.assertIn(f"(getActorRoom(SpeakerRobot) == VAR_ROOM && getObjectNewDir(SpeakerRobot) == {angle})", code)
        self.assertIn("ASGameVar_AlarmAcknowledged", code)

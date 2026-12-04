"""A Station author can change the real costume and react to it in a puzzle."""
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition


ACTOR = "SpeakerTechnician"
ORIGINAL = "StationTechnicianCostume"
DISGUISE = "StationRobotCostume"
PANEL = ("Service", "StatusPanel", "Pull")
PULL = "|".join(PANEL)
ACTION = "Kostüm wechseln"


class NativeCostumeChangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_two_exclusive_costumes_in_one_ordinary_interaction(self):
        raw = self.raw
        for wearing, change_to in ((ORIGINAL, DISGUISE), (DISGUISE, ORIGINAL)):
            raw = append_sequence_step(raw, *PANEL, ACTION, ACTOR, None, change_to, None)
            raw = set_sequence_condition(raw, PULL, f"native:actor-costume:{ACTOR}:{wearing}", 1)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        variants = [row for row in doc.interaction_sequences if
                    (row.room, row.hotspot_id, row.verb) == PANEL]
        self.assertEqual(len(variants), 2)
        service = next(room for room in doc.rooms if room.name == PANEL[0])
        source = inject_interaction_sequences(
            scummc_room_source(service), service.name, doc.interaction_sequences,
            doc.actors, doc.costumes, service, (*doc.sound_assets, *doc.device_sound_assets),
            inventory_rooms=doc.rooms)
        for wearing, change_to in ((ORIGINAL, DISGUISE), (DISGUISE, ORIGINAL)):
            self.assertRegex(source, rf"getActorCostume\({ACTOR}\)\s*==\s*(?:ResRoom::)?{wearing}Cost")
            self.assertRegex(source, rf"setActorCostume\((?:ResRoom::)?{change_to}Cost\)")
        self.assertIn("ASGameVar_AlarmAcknowledged", source)

    def test_refuses_missing_costume_and_missing_actor(self):
        for actor, costume in ((ACTOR, "MissingCostume"), ("MissingActor", ORIGINAL)):
            with self.subTest(actor=actor, costume=costume), self.assertRaisesRegex(ValueError, "Kostüm"):
                append_sequence_step(self.raw, *PANEL, ACTION, actor, None, costume, None)

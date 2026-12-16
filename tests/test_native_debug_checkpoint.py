"""Preserve an author checkpoint and emit only the SCUMM v6 debug channel."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, sequence_steps
from examples.build_station import EXAMPLE, author_project


LABEL = "Testmarke protokollieren"


class DebugCheckpointTest(unittest.TestCase):
    def test_native_channel_and_text_boundaries(self):
        step = RoomNoticeStep('FREIGABE 100% "OK"', presentation="debug")
        self.assertEqual(emit_room_notice(step, ""), 'dbgPrintBegin();\ndbgPrint("FREIGABE 100%% \\"OK\\"");\n')
        with self.assertRaisesRegex(ValueError, "Position"):
            RoomNoticeStep("CHECK", 30, 30, presentation="debug")
        self.assertIsInstance(RoomNoticeStep("A" * 499, presentation="debug"), RoomNoticeStep)
        with self.assertRaisesRegex(ValueError, "499 SCUMM-Textbytes"):
            RoomNoticeStep("A" * 500, presentation="debug")

    def test_authoring_round_trip_exports_the_chosen_ordinary_interaction(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", LABEL,
                                   None, None, None, None, subtitle="CHECK BEACON")
        _, saved = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(saved, "Service|StatusPanel|Pull", 0)
        self.assertEqual((fields[0], fields[5], fields[6], fields[8]), (LABEL,None,None,"CHECK BEACON"))
        self.assertEqual(sequence_steps(saved, "Service|StatusPanel|Pull"), ("Testmarke: CHECK BEACON",))
        doc = parse_document(saved)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        trace = source.split("case Pull:", 1)[1].split("case ", 1)[0].split("object ", 1)[0]
        self.assertIn('dbgPrint("CHECK BEACON");', trace)
        self.assertNotIn('waitForMessage()', trace)

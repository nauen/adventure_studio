"""A modal authoring step emits the real classic banner, never a fake delay."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project


class NativeModalMessageTest(unittest.TestCase):
    def test_modal_uses_contrasting_classic_gui_colors_and_keeps_percent_literal(self):
        step = RoomNoticeStep("CHECK 100% COMPLETE", presentation="modal")
        emitted = emit_room_notice(step, "    ", palette=((0, 0, 0), (250, 250, 250), (240, 0, 10)))
        self.assertIn("dimInt(VAR_GUI_COLORS,49);", emitted)
        self.assertIn("VAR_GUI_COLORS[25] = 1;", emitted)
        self.assertIn("VAR_GUI_COLORS[26] = 0;", emitted)
        self.assertIn('sysPrint("CHECK 100%%%% COMPLETE");', emitted)
        self.assertNotIn("waitForMessage", emitted)
        with self.assertRaisesRegex(ValueError, "Position"):
            RoomNoticeStep("CHECK", 30, 30, presentation="modal")
        with self.assertRaisesRegex(ValueError, "499 SCUMM-Textbytes"):
            RoomNoticeStep("A" * 498 + "%", presentation="modal")

    def test_modal_roundtrips_and_appears_only_in_the_normal_playable_branch(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Bestätigung anzeigen",
                                   None, None, None, None, subtitle="CONFIRM TERMINAL")
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 28, subtitle="TERMINAL CONFIRMED")
        raw = set_sequence_skippable(raw, "Service|StatusPanel|Close", True)
        reopened_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, reopened_story)
        self.assertEqual(sequence_step_fields(reopened, "Service|StatusPanel|Close", 0)[0],
                         "Bestätigung anzeigen")
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        service = source.split("object StatusPanel {", 1)[1].split("object Technician {", 1)[0]
        normal, skipped = service.split("case Close:", 1)[1].split("case ", 1)[0].split("override", 1)
        self.assertLess(normal.index('sysPrint("CONFIRM TERMINAL")'),
                        normal.index('print("TERMINAL CONFIRMED")'))
        self.assertNotIn("sysPrint", skipped)

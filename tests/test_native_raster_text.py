"""Drawing directly on screen is not a spoken or timed caption."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


class NativeRasterTextTest(unittest.TestCase):
    def test_authored_raster_text_cannot_change_active_caption_or_actor_speech(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Bildtext zeichnen",
                                   None, None, None, None, 120, 54, subtitle="RASTER LABEL")
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 28, subtitle="ORDINARY NOTICE")
        reopened_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, reopened_story)
        self.assertEqual(sequence_step_fields(reopened, "Service|StatusPanel|Pull", 0)[0],
                         "Bildtext zeichnen")
        self.assertEqual(sequence_step_fields(reopened, "Service|StatusPanel|Close", 0)[0],
                         "Raummeldung anzeigen")
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        service = source.split("object StatusPanel {", 1)[1].split("object Technician {", 1)[0]
        raster = service.split("case Pull:", 1)[1].split("case ", 1)[0]
        self.assertIn("cursorPrintAt(120,54)", raster)
        self.assertIn('cursorPrint("RASTER LABEL");', raster)
        for not_raster in ("waitForMessage(", "actorSay(", "egoSay(", "printBegin("):
            self.assertNotIn(not_raster, raster)
        caption = service.split("case Close:", 1)[1].split("case ", 1)[0]
        self.assertIn('print("ORDINARY NOTICE");', caption)
        self.assertIn('waitForMessage();', caption)

    def test_raster_has_its_own_stock_charset_buffer_boundary(self):
        from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice
        self.assertIn("cursorPrint(", emit_room_notice(RoomNoticeStep("A" * 269, presentation="raster"), ""))
        with self.assertRaisesRegex(ValueError, "269 SCUMM-Textbytes"):
            RoomNoticeStep("A" * 270, presentation="raster")
        self.assertIn("print(", emit_room_notice(RoomNoticeStep("A" * 511), ""))

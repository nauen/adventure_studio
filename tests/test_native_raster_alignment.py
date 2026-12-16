"""A raster caption can be centered or clipped without changing following text."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


class NativeRasterAlignmentTest(unittest.TestCase):
    def test_scoped_choices_survive_normal_project_reopen_and_export(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Bildtext zeichnen",
                                   None, None, None, 172, 150, 54, "center", "CENTERED LABEL")
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Bildtext zeichnen",
                                   None, None, None, None, None, None, None, "NORMAL LABEL")
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, "Service|StatusPanel|Pull", 0)
        self.assertEqual((fields[7], fields[4]), ("center", 172),
                         "normal action must retain alignment and the optional right edge")
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, inventory_rooms=doc.rooms)
        panel = source.split("object StatusPanel {", 1)[1].split("object Technician {", 1)[0]
        pull = panel.split("case Pull:", 1)[1].split("case ", 1)[0]
        close = panel.split("case Close:", 1)[1].split("case ", 1)[0]
        self.assertLess(pull.index("cursorPrintAt(150,54)"), pull.index("cursorPrintCenter()"))
        self.assertLess(pull.index("cursorPrintClipped(172)"), pull.index('cursorPrint("CENTERED LABEL")'))
        self.assertNotIn("cursorPrintEnd()", pull)
        self.assertIn("cursorPrintBegin()", close)
        self.assertNotIn("cursorPrintCenter()", close)
        self.assertNotIn("cursorPrintClipped(", close)

    def test_explicit_zero_right_edge_is_distinct_from_no_override(self):
        default = RoomNoticeStep("LABEL", presentation="raster")
        clipped = RoomNoticeStep("LABEL", presentation="raster", clip_right=0)
        self.assertNotIn("cursorPrintClipped(", emit_room_notice(default, ""))
        self.assertIn("cursorPrintClipped(0);", emit_room_notice(clipped, ""))

"""One authored text default controls the shared native message channel."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep, SHARED_TEXT_LAYOUT_KIND, emit_room_notice
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


class SharedTextLayoutTest(TestCase):
    def test_public_action_roundtrips_and_exports_one_persistent_slot(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), root / "seed"))
            raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", SHARED_TEXT_LAYOUT_KIND,
                                       None, None, "color:3", None, 168, 50, "left", "", text_right=275)
            raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Gesprochene Zeile",
                                       None, None, None, None, subtitle="SCOPE")
            doc = parse_document(raw)
            fields = sequence_step_fields(raw, "Service|StatusPanel|Close", 0)
            self.assertEqual(fields, (SHARED_TEXT_LAYOUT_KIND, None, None, "color:3", 275, 168, 50, "left", ""))
            dest = root / "source"
            export_document(doc, dest)
            out = inject_interaction_sequences((dest / "Service.scc").read_text(), "Service",
                                               doc.interaction_sequences, doc.actors, doc.costumes,
                                               next(r for r in doc.rooms if r.name == "Service"))
            target = ("printBegin();\n            printAt(168,50);\n            printLeft();\n"
                      "            printClipped(275);\n            printColor(3);\n            printEnd();")
            self.assertIn(target, out)
            self.assertLess(out.index(target), out.index('egoSay("SCOPE");'))
            self.assertNotIn("cursorPrintEnd();", out)
            self.assertNotIn('print("");', out)

    def test_invalid_partial_or_misplaced_text_default_is_rejected(self):
        for args in (("", 168, None, "shared-layout", "left"),
                     ("Not part of this action", 168, 50, "shared-layout", "center"),
                     ("", 168.5, 50, "shared-layout", "center")):
            with self.assertRaises(ValueError):
                RoomNoticeStep(*args)
        existing = RoomNoticeStep("Original")
        self.assertEqual(emit_room_notice(existing, ""),
                         'printBegin();\nprint("Original");\nwaitForMessage();\nprintBegin();\n')

    def test_raster_default_roundtrips_and_only_persists_in_drawing_channel(self):
        from adventure_studio.scumm_room_notice import RASTER_TEXT_LAYOUT_KIND

        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        key = "Service|StatusPanel|Close"
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", RASTER_TEXT_LAYOUT_KIND,
                                   None, None, "color:3", None, 168, 50, "left", "", text_right=275)
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", "Bildtext zeichnen",
                                   None, None, "text-default", None, subtitle="SCOPE")
        steps = next(s.steps for s in parse_document(raw).interaction_sequences
                     if (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Close"))
        first, second = steps
        self.assertEqual(sequence_step_fields(raw, key, 0),
                         (RASTER_TEXT_LAYOUT_KIND, None, None, "color:3", 275, 168, 50, "left", ""))
        self.assertEqual(emit_room_notice(first, ""),
                         "cursorPrintBegin();\ncursorPrintAt(168,50);\ncursorPrintLeft();\n"
                         "cursorPrintClipped(275);\ncursorPrintColor(3);\ncursorPrintEnd();\n")
        self.assertEqual(emit_room_notice(second, ""), 'cursorPrintBegin();\ncursorPrint("SCOPE");\n')
        with self.assertRaises(ValueError):
            RoomNoticeStep("Do not display this", 168, 50, "raster-layout", "left")

"""Prepared regression: existing picture-text keeps its native imprint."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, InteractionSequence, canonical_json, parse_document
from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice


class RasterTextLifetimeTest(TestCase):
    def test_existing_picture_text_and_temporary_overlay_use_distinct_stock_paths(self):
        old = RoomNoticeStep("Recorded", 72, 64, "raster")
        temporary = replace(old, imprint=False)
        self.assertNotIn("cursorPrintMumble();", emit_room_notice(old, ""))
        self.assertIn("cursorPrintMumble();", emit_room_notice(temporary, ""))
        self.assertIn('cursorPrint("Recorded");', emit_room_notice(temporary, ""))

        seq = InteractionSequence("Harbor", "Door", "Open", (old, temporary))
        doc = GameDocument("RasterLifetime", (scrolling_fixture(), destination_fixture()), interaction_sequences=(seq,))
        raw = canonical_json(doc)
        saved = parse_document(raw)
        self.assertEqual(raw, canonical_json(saved))
        self.assertEqual([step.imprint for step in saved.interaction_sequences[0].steps], [True, False])
        self.assertEqual(raw.count('"imprint"'), 1)

    def test_room_message_channels_cannot_request_a_raster_only_flag(self):
        with self.assertRaises(ValueError):
            RoomNoticeStep("Recorded", 72, 64, "notice", imprint=False)

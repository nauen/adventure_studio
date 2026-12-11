"""Prepared RED contracts for a bounded line in the existing native channels."""
import unittest

from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice
from adventure_studio.scumm_speech_placement import SpeechPlacement, emit_positioned_speech


class BoundedNativeTextTest(unittest.TestCase):
    def test_speaking_keeps_original_speaker_and_temporary_right_edge(self):
        placement = SpeechPlacement(24, 88, "left", clip_right=122)
        result = emit_positioned_speech(placement, "Technician", '"Check all control panels."', "")
        self.assertIn("actorPrintBegin(Technician);", result)
        self.assertLess(result.index("actorPrintClipped(122);"), result.index('actorPrint("'))
        self.assertTrue(result.endswith("waitForMessage();\negoPrintBegin();\n"))
        self.assertNotIn("actorPrintEnd();", result)
        self.assertNotIn("Clipped", emit_positioned_speech(
            SpeechPlacement(24, 88, "left"), None, '"Unchanged"', ""))

    def test_current_player_uses_same_left_alignment_and_clipping_after_speaker_selection(self):
        placement = SpeechPlacement(24, 88, "left", clip_right=122)
        text = '"Check all control panels."'
        selected = emit_positioned_speech(placement, "Technician", text, "")
        current = emit_positioned_speech(placement, None, text, "")
        self.assertEqual(current, selected.replace("actorPrintBegin(Technician);", "egoPrintBegin();", 1))
        self.assertIn("actorPrintLeft();\nactorPrintClipped(122);\n", current)

    def test_spoken_room_notice_uses_print_channel_not_raster_channel(self):
        bounded = RoomNoticeStep("Check all control panels.", 24, 88, clip_right=122)
        result = emit_room_notice(bounded, "")
        self.assertLess(result.index("printClipped(122);"), result.index('print("'))
        self.assertTrue(result.endswith("waitForMessage();\nprintBegin();\n"))
        self.assertNotIn("cursorPrint", result)
        for presentation in ("debug", "modal"):
            with self.subTest(presentation=presentation), self.assertRaises(ValueError):
                RoomNoticeStep("Check panels.", presentation=presentation, clip_right=122)

"""The source encoder keeps display text out of script syntax."""
import unittest

from adventure_studio.scumm_room_notice import RoomNoticeStep, emit_room_notice, room_notice_literal


class ScummRoomNoticeTest(unittest.TestCase):
    def test_literal_and_temporary_screen_position(self):
        step = RoomNoticeStep('95% "bereit" \\ Nord\nSüd', 120, 76)
        source = emit_room_notice(step, "    ", lambda char: 128 if char == "ü" else ord(char))
        self.assertIn(r'print("95%% \"bereit\" \\ Nord\nS\x80d");', source)
        self.assertIn("printAt(120,76);", source)
        self.assertTrue(source.endswith("    waitForMessage();\n    printBegin();\n"))
        self.assertNotIn("printEnd(", source)
        self.assertNotIn("printAt(", emit_room_notice(RoomNoticeStep("Bereit"), ""))

    def test_native_encoded_byte_length_not_voice_form_limit(self):
        self.assertEqual(len(room_notice_literal("A" * 511)), 513)
        with self.assertRaisesRegex(ValueError, "511"):
            room_notice_literal("A" * 510 + "\n")
        with self.assertRaisesRegex(ValueError, "Schriftzeichen"):
            room_notice_literal("\0")
        with self.assertRaisesRegex(ValueError, "Schriftzeichen"):
            room_notice_literal("ä")

    def test_coordinates_are_all_or_nothing(self):
        for x, y in ((None, 0), (False, 2), (32768, 0)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                RoomNoticeStep("Text", x, y)

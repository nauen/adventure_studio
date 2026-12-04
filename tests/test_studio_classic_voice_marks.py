import unittest

from adventure_studio.studio_classic_voice_marks import format_voice_marks, parse_voice_marks


class VoiceMarkFormTest(unittest.TestCase):
    def test_native_clock_order_is_kept_and_blank_means_unmarked_native_voice(self):
        for text, ticks in (("42, 94, 143",(42,94,143)), ("0, 0, 65534",(0,0,65534)), ("",()), (None,())):
            with self.subTest(text=text):
                self.assertEqual(parse_voice_marks(text),ticks)
                self.assertEqual(parse_voice_marks(format_voice_marks(ticks)),ticks)

    def test_does_not_drop_invalid_values_or_reorder_authored_input(self):
        for text in ("42,,94","42;94","42,","-1", "1.5", "94,42", "65535"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_voice_marks(text)

from unittest import TestCase

from adventure_studio.scumm_held_key import HELD_KEY_NAMES, HeldKeySample


class HeldKeySampleTest(TestCase):
    def test_named_choices_keep_legacy_navigation_aliases(self):
        self.assertEqual(HeldKeySample("Held", HELD_KEY_NAMES["A (klein)"]).scummc(), "getKeyState(97)")
        self.assertEqual(HeldKeySample("Held", HELD_KEY_NAMES["A (groß)"]).scummc(), "getKeyState(65)")
        self.assertEqual(HELD_KEY_NAMES["Pfeil links / 4"], 331)
        self.assertEqual(HELD_KEY_NAMES["Einfügen / Nummernblock 7"], 327)
        self.assertNotIn("Pos1", HELD_KEY_NAMES)

    def test_invalid_operands_are_rejected_before_script_generation(self):
        for value in (True, -1, 512, "a"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                HeldKeySample("Held", value)
        self.assertTrue(all(0 <= code < 512 for code in HELD_KEY_NAMES.values()))

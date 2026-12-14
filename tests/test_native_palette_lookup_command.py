from unittest import TestCase

from adventure_studio.scumm_palette_lookup import SamplePaletteColorStep


class NativePaletteLookupCommandTest(TestCase):
    def test_keeps_the_native_color_match_instead_of_inlining_an_author_palette(self):
        self.assertEqual(SamplePaletteColorStep("Matched", (252, 4, 252)).scummc(), "getColor(252,4,252)")
        self.assertEqual(SamplePaletteColorStep("White", (255, 255, 255)).scummc(), "getColor(255,255,255)")

    def test_validates_rgb_channels_without_accepting_syntax(self):
        for rgb in ((0, 0), (True, 1, 2), (-1, 0, 0), (0, 256, 0), ("255", 4, 1), [1, 2, 3]):
            with self.subTest(rgb=rgb), self.assertRaises(ValueError):
                SamplePaletteColorStep("Matched", rgb)

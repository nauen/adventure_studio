"""Bounds for a native classic VGA playfield capture."""
from unittest import TestCase

from adventure_studio.scumm_cursor import PlayfieldCursorStep


class PlayfieldCursorGeometryTest(TestCase):
    def test_exact_unpadded_crop_and_hotspot(self):
        step = PlayfieldCursorStep((111, 63), (100, 54), (11, 9), 19)
        self.assertEqual(step.scummc(), [
            "setCursorHotspot(11,9);", "grabCursor(100,54,12,10);", "setCursorTransparency(19);",
        ])

    def test_active_playfield_edges(self):
        step = PlayfieldCursorStep((319, 143), (319, 149))
        with self.assertRaisesRegex(ValueError, "aktiven Spielbereich"):
            step.scummc()
        self.assertEqual(step.scummc((143, 150))[-1], "grabCursor(319,143,1,7);")
        with self.assertRaisesRegex(ValueError, "aktiven Spielbereich"):
            step.scummc((144, 150))

    def test_cursor_capacity_uses_actual_pixels_not_import_padding(self):
        self.assertEqual(PlayfieldCursorStep((0, 0), (127, 127)).scummc()[-1],
                         "grabCursor(0,0,128,128);")
        with self.assertRaisesRegex(ValueError, "Zeigerspeicher"):
            PlayfieldCursorStep((0, 0), (128, 127))

    def test_invalid_source_or_hotspot_is_not_emitted(self):
        for first, second, hotspot in (
            ((-1, 0), (1, 1), (0, 0)), ((319, 0), (320, 1), (0, 0)),
            ((0, 0), (1, 200), (0, 0)), ((0, 0), (1, 1), (2, 1)),
            ((True, 0), (1, 1), (0, 0)),
        ):
            with self.subTest(first=first, second=second, hotspot=hotspot), self.assertRaises(ValueError):
                PlayfieldCursorStep(first, second, hotspot)

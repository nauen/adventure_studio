"""Protect the native converter while preserving actor-authored BMP slot order."""
from struct import pack
import unittest

from adventure_studio.studio_bitmap_charset import canonical_scumm_charset_bitmap, inspect_scumm_charset_bitmap


def indexed_bitmap(rows, colors=3):
    width, height = len(rows[0]), len(rows)
    stride = (width + 3) & ~3
    pixels = b"".join(bytes(row).ljust(stride, b"\0") for row in reversed(rows))
    palette = b"".join(bytes((8 * i, 4 * i, 12 * i, 0)) for i in range(colors))
    offset = 14 + 40 + len(palette)
    return (pack("<2sIII", b"BM", offset + len(pixels), 0, offset)
            + pack("<IiiHHIIiiII", 40, width, height, 1, 8, 0, len(pixels), 0, 0, colors, 0)
            + palette + pixels)


def bordered_sheet():
    return indexed_bitmap([
        [0,0,0,0,0,0,0,0,0,0],
        [0,2,2,2,2,0,2,2,2,0],
        [0,2,1,1,0,0,2,1,0,0],
        [0,2,1,0,0,0,2,1,0,0],
        [0,2,0,0,0,0,2,0,0,0],
        [0,0,0,0,0,0,0,0,0,0],
    ])


class BitmapCharsetPreflightTest(unittest.TestCase):
    def test_scummc_borders_respect_origin_and_slots(self):
        plan = inspect_scumm_charset_bitmap(bordered_sheet(), 128)
        self.assertEqual((plan.width, plan.height, plan.colors, plan.base_slot), (10, 6, 3, 128))
        self.assertEqual([(g.slot, g.x, g.y, g.width, g.height) for g in plan.glyphs],
                         [(128,2,2,2,2), (129,7,2,1,2)])
        self.assertEqual(inspect_scumm_charset_bitmap(bordered_sheet(), 254).glyphs[-1].slot, 255)

    def test_v6_slot_overflow_and_truncated_bmp_fail_before_any_external_tool(self):
        with self.assertRaisesRegex(ValueError, "255"):
            inspect_scumm_charset_bitmap(bordered_sheet(), 255)
        with self.assertRaisesRegex(ValueError, "unvollständig"):
            inspect_scumm_charset_bitmap(bordered_sheet()[:-2], 0)
        with self.assertRaisesRegex(ValueError, "0 bis 255"):
            inspect_scumm_charset_bitmap(bordered_sheet(), True)

    def test_known_scummc_palette_cases_are_not_passed_through_to_corrupt_export(self):
        source = indexed_bitmap([[0]*6]*6, colors=8)
        with self.assertRaisesRegex(ValueError, "6–9"):
            inspect_scumm_charset_bitmap(source, 0)
        with self.assertRaisesRegex(ValueError, "keine Glyphen"):
            inspect_scumm_charset_bitmap(indexed_bitmap([[0]*6]*6), 0)

    def test_odd_width_indexed_input_is_normalized_without_changing_slots(self):
        rows = [
            [0,0,0,0,0,0,0],
            [0,2,2,2,2,0,0],
            [0,2,1,1,0,0,0],
            [0,2,1,0,0,0,0],
            [0,2,0,0,0,0,0],
            [0,0,0,0,0,0,0],
        ]
        packed = b"".join(bytes((row[0]*16+row[1], row[2]*16+row[3], row[4]*16+row[5], row[6]*16))
                          for row in reversed(rows))
        offset = 54 + 12
        palette = b"".join(bytes((8*i,4*i,12*i,0)) for i in range(3))
        source = (pack("<2sIII", b"BM", offset + len(packed), 0, offset)
                  + pack("<IiiHHIIiiII", 40, 7, 6, 1, 4, 0, len(packed), 0, 0, 3, 0)
                  + palette + packed)
        decoded, canonical = canonical_scumm_charset_bitmap(source, 128)
        self.assertEqual(canonical, indexed_bitmap(rows))
        self.assertEqual(decoded, inspect_scumm_charset_bitmap(canonical, 128))

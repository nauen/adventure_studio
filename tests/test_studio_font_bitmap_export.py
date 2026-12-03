from io import BytesIO
from struct import pack
import unittest

from PIL import Image

from adventure_studio.studio_font_bitmap_export import render_native_font_bitmap


def font(glyph_slots):
    # Source representation is the real standalone ScummC CHAR format, with
    # 2-bit 2x2 glyphs [1,2;3,0] and signed placement offsets.
    offsets, records = [], bytearray()
    for entry in glyph_slots:
        if entry is None:
            offsets.append(0)
            continue
        x, y = entry
        offsets.append(4 + 4 * len(glyph_slots) + len(records))
        records.extend(pack("<BBbbB", 2, 2, x, y, 0x6C))
    body = pack("<H", 0x0363) + bytes(range(1, 16))
    body += pack("<BBH", 2, 2, len(offsets))
    body += pack(f"<{len(offsets)}I", *offsets) + records
    return b"CHAR" + pack(">I", 12 + len(body)) + pack("<I", len(body) - 11) + body


class TestFontBitmapExport(unittest.TestCase):
    def test_exact_row_boundary_retains_last_glyph_and_signed_offsets(self):
        sheet = render_native_font_bitmap(font([(-1, -1), (0, 0)]), width=18, space=3)
        self.assertEqual((sheet.width, sheet.height, sheet.columns), (18, 9, 2))
        img = Image.open(BytesIO(sheet.bmp))
        self.assertEqual(img.mode, "P")
        self.assertEqual(img.getpixel((2, 2)), 4)
        self.assertEqual(img.getpixel((3, 3)), 1)
        self.assertEqual(img.getpixel((4, 3)), 2)
        self.assertEqual(img.getpixel((3, 4)), 3)
        self.assertEqual(img.getpixel((13, 4)), 1)
        self.assertEqual(img.getpixel((14, 4)), 2)
        self.assertEqual(img.getpixel((13, 5)), 3)

    def test_sparse_upper_byte_preserves_slot_grid_and_palette(self):
        sheet = render_native_font_bitmap(font([None] * 255 + [(0, 0)]), width=128,
                                          space=3, palette_size=17)
        img = Image.open(BytesIO(sheet.bmp))
        self.assertEqual((sheet.columns, sheet.height, sheet.populated_slots), (16, 128, (255,)))
        self.assertEqual(img.getpixel((3, 3)), 0)
        self.assertEqual(img.getpixel((122, 122)), 16)
        self.assertEqual(img.getpixel((123, 123)), 1)
        self.assertEqual(img.getpixel((124, 124)), 0)
        self.assertEqual(img.getpalette()[48:51], [255, 0, 0])

    def test_narrow_output_and_small_palette_are_explained(self):
        source = font([(0, 0)])
        with self.assertRaisesRegex(ValueError, "zu schmal"):
            render_native_font_bitmap(source, width=7, space=3)
        with self.assertRaisesRegex(ValueError, "mindestens 5"):
            render_native_font_bitmap(source, palette_size=4)


class TestFontBitmapCallback(unittest.TestCase):
    def test_creates_real_bitmap_download_from_a_file_and_rejects_bad_options(self):
        from pathlib import Path
        from shutil import rmtree
        from tempfile import TemporaryDirectory
        from adventure_studio.studio_font_bitmap_export_controls import review_font_bitmap_export

        with TemporaryDirectory() as work:
            source = Path(work) / "original.CHAR"
            source.write_bytes(font([(0, 0), None, (-1, 0)]))
            status, preview, download = review_font_bitmap_export(str(source), 80, 8, None)
            output = Path(download)
            try:
                self.assertIn("2 Glyphen", status)
                self.assertEqual(preview.mode, "RGB")
                with Image.open(output) as bitmap:
                    self.assertEqual(bitmap.mode, "P")
                    self.assertEqual(bitmap.size, preview.size)
                with self.assertRaisesRegex(ValueError, "ganze Zahl"):
                    review_font_bitmap_export(str(source), 80.5, 8, None)
            finally:
                rmtree(output.parent)

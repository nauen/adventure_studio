import unittest

from adventure_studio.studio_indexed_palette import (
    IndexedArtwork, join_artwork_palettes, read_indexed_artwork, swap_palette_slots,
)


COLORS = ((0, 0, 0), (12, 38, 97), (221, 12, 22), (12, 38, 97))
PHOTO = IndexedArtwork(3, 2, COLORS, bytes((1, 3, 2, 0, 2, 1)))
SWATCHES = IndexedArtwork(2, 1, ((5, 6, 7), (220, 220, 220)), b"\0\1")


class IndexedPaletteToolsTest(unittest.TestCase):
    def test_exact_bmp_palette_and_order(self):
        self.assertEqual(read_indexed_artwork(PHOTO.bmp()), PHOTO)

    def test_swaps_two_indices_including_duplicate_room_colors(self):
        result = swap_palette_slots(PHOTO, 1, 2)
        self.assertEqual(result.palette, (COLORS[0], COLORS[2], COLORS[1], COLORS[3]))
        self.assertEqual(result.indices, bytes((2, 3, 1, 0, 1, 2)))
        self.assertEqual(result.preview().tobytes(), PHOTO.preview().tobytes())
        self.assertEqual(read_indexed_artwork(result.bmp()), result)

    def test_join_keeps_duplicate_entries_and_shifts_selected_picture(self):
        joined = join_artwork_palettes((SWATCHES, PHOTO, SWATCHES), 1)
        self.assertEqual(joined.palette, SWATCHES.palette + PHOTO.palette + SWATCHES.palette)
        self.assertEqual(joined.indices, bytes((3, 5, 4, 2, 4, 3)))
        self.assertEqual(joined.preview().tobytes(), PHOTO.preview().tobytes())
        self.assertEqual(read_indexed_artwork(joined.bmp()), joined)

    def test_invalid_indices_and_native_limit(self):
        with self.assertRaisesRegex(ValueError, "Palettenplätze"):
            swap_palette_slots(PHOTO, 4, 0)
        with self.assertRaisesRegex(ValueError, "höchstens 256"):
            join_artwork_palettes((PHOTO,) * 65)
        with self.assertRaises(ValueError):
            read_indexed_artwork(PHOTO.bmp()[:-1])


class PaletteDownloadTest(unittest.TestCase):
    def test_browser_callbacks_generate_real_bitmap_and_do_not_rewrite_sources(self):
        from pathlib import Path
        import shutil
        from tempfile import TemporaryDirectory
        from adventure_studio.studio_indexed_palette_controls import review_palette_join, review_palette_swap

        with TemporaryDirectory() as work:
            photo = Path(work) / "photo.bmp"
            swatches = Path(work) / "palette.bmp"
            photo.write_bytes(PHOTO.bmp())
            swatches.write_bytes(SWATCHES.bmp())
            partial = []
            try:
                caption, image, path = review_palette_swap(str(photo), 1, 2)
                partial.append(Path(path).parent)
                self.assertIn("1 und 2", caption)
                self.assertEqual(image.tobytes(), PHOTO.preview().tobytes())
                self.assertEqual(read_indexed_artwork(Path(path).read_bytes()), swap_palette_slots(PHOTO, 1, 2))
                caption, image, path = review_palette_join([str(swatches), str(photo)], 1)
                partial.append(Path(path).parent)
                self.assertIn("Datei 2", caption)
                self.assertEqual(image.tobytes(), PHOTO.preview().tobytes())
                self.assertEqual(read_indexed_artwork(Path(path).read_bytes()), join_artwork_palettes((SWATCHES, PHOTO), 1))
                self.assertEqual(photo.read_bytes(), PHOTO.bmp())
                self.assertEqual(swatches.read_bytes(), SWATCHES.bmp())
            finally:
                for folder in partial:
                    shutil.rmtree(folder)


class PaletteImageInputsTest(unittest.TestCase):
    def test_indexed_png_preserves_duplicate_paint_colors_and_slots(self):
        from io import BytesIO
        from PIL import Image

        canvas = Image.frombytes("P", (PHOTO.width, PHOTO.height), PHOTO.indices)
        canvas.putpalette([x for rgb in COLORS for x in rgb])
        output = BytesIO()
        canvas.save(output, format="PNG", bits=2)
        decoded = read_indexed_artwork(output.getvalue())
        self.assertEqual(decoded, PHOTO)
        alpha = BytesIO()
        canvas.save(alpha, format="PNG", bits=2, transparency=0)
        with self.assertRaisesRegex(ValueError, "Transparenz"):
            read_indexed_artwork(alpha.getvalue())

    def test_odd_width_four_bit_bmp_keeps_left_to_right_indices(self):
        from struct import pack

        palette = b"".join(bytes((blue, green, red, 0)) for red, green, blue in COLORS)
        offset = 54 + len(palette)
        bottom_up = bytes((0x02, 0x10, 0, 0, 0x13, 0x20, 0, 0))
        encoded = (pack("<2sIII", b"BM", offset + 8, 0, offset)
                   + pack("<IiiHHIIiiII", 40, 3, 2, 1, 4, 0, 8, 0, 0, len(COLORS), 0)
                   + palette + bottom_up)
        self.assertEqual(read_indexed_artwork(encoded), PHOTO)

from io import BytesIO
import unittest
from zipfile import ZipFile

from adventure_studio.studio_indexed_palette import read_indexed_artwork
from adventure_studio.studio_indexed_tiles import split_indexed_artwork
from test_studio_indexed_palette import PHOTO, SWATCHES


class IndexedTileArchiveTest(unittest.TestCase):
    def split(self, *sources, width=2, height=2, **options):
        output = BytesIO()
        plan = split_indexed_artwork(sources, width, height, output, **options)
        with ZipFile(output) as bundle:
            return [(name, read_indexed_artwork(bundle.read(name))) for name in bundle.namelist()], plan

    def test_multiple_sheets_keep_palette_indices_and_continuous_names(self):
        items, plan = self.split(PHOTO, SWATCHES, width=1, height=1, prefix="Pose",
                                 pattern="x-{name}-{n:03d}.bmp")
        self.assertEqual([name for name, _ in items], [f"x-Pose-{i:03}.bmp" for i in range(8)])
        self.assertEqual(plan.partial, 0)
        self.assertEqual(tuple(p.indices[0] for _, p in items), tuple(PHOTO.indices + SWATCHES.indices))
        self.assertTrue(all(tile.palette == PHOTO.palette for _, tile in items[:6]))
        self.assertEqual(items[-1][1].palette, SWATCHES.palette)

    def test_crop_pad_and_discard_have_unambiguous_partial_cells(self):
        cropped, plan = self.split(PHOTO)
        self.assertEqual((plan.count, plan.partial), (2, 1))
        self.assertEqual((cropped[1][1].width, cropped[1][1].indices), (1, b"\x02\x01"))
        filled, plan = self.split(PHOTO, edge="pad", fill=3)
        self.assertEqual((filled[1][1].width, filled[1][1].indices), (2, b"\x02\x03\x01\x03"))
        complete, plan = self.split(PHOTO, edge="complete")
        self.assertEqual((plan.count, plan.partial, complete[0][1].indices), (1, 1, b"\x01\x03\x00\x02"))

    def test_long_legal_flat_names_and_crop_grid_are_not_cut_off_by_editor_quotas(self):
        prefix = "A" * 95
        names, _ = self.split(PHOTO, prefix=prefix, pattern="{name}-{n:012d}.bmp")
        self.assertEqual(names[0][0], prefix + "-000000000000.bmp")
        very_wide, _ = self.split(PHOTO, width=100001, height=2, pattern="x" * 170 + "{n}.bmp")
        self.assertEqual(very_wide[0][0], "x" * 170 + "0.bmp")
        self.assertEqual(very_wide[0][1].indices, PHOTO.indices)

    def test_oversize_zip_filename_is_refused_before_formatter_allocates_it(self):
        with self.assertRaisesRegex(ValueError, "ZIP-Dateiname|ZIP-Format"):
            self.split(PHOTO, pattern="{n:099999999999d}.bmp")
        with self.assertRaisesRegex(ValueError, "ZIP-Dateiname|ZIP-Format"):
            self.split(PHOTO, prefix="ä" * 32768, pattern="{name}-{n}.bmp")

    def test_refuses_ambiguous_names_and_unavailable_padding(self):
        with self.assertRaisesRegex(ValueError, "eigenen Dateinamen"):
            self.split(PHOTO, pattern="{name}.bmp")
        with self.assertRaisesRegex(ValueError, "einfachen Namen|Dateizeichen"):
            self.split(PHOTO, pattern="../{name}-{n}.bmp")
        with self.assertRaisesRegex(ValueError, "Randfarbe"):
            self.split(PHOTO, edge="pad", fill=4)


class IndexedTileDownloadTest(unittest.TestCase):
    def test_creates_download_without_changing_original_art(self):
        from pathlib import Path
        from shutil import rmtree
        from tempfile import TemporaryDirectory
        from adventure_studio.studio_indexed_tile_controls import generate_indexed_tiles

        with TemporaryDirectory() as work:
            photo = Path(work) / "photo.bmp"
            photo.write_bytes(PHOTO.bmp())
            status, _, outfile = generate_indexed_tiles([str(photo)], 2, 2, "frame",
                                                         "{name}-{n:02d}.bmp", "crop", None)
            try:
                self.assertIn("2 BMP-Kacheln; 1 Randfelder", status)
                with ZipFile(outfile) as bundle:
                    self.assertEqual(bundle.namelist(), ["frame-00.bmp", "frame-01.bmp"])
                self.assertEqual(photo.read_bytes(), PHOTO.bmp())
            finally:
                rmtree(Path(outfile).parent)

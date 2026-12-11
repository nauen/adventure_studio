"""A palette swap preserves each picture separately across a batch."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from PIL import Image

from adventure_studio.studio_indexed_palette import IndexedArtwork, read_indexed_artwork, swap_palette_slots
from adventure_studio.studio_indexed_palette_controls import review_palette_swap
from test_studio_indexed_palette import PHOTO, SWATCHES


class IndexedPaletteBatchTest(TestCase):
    def test_batch_keeps_both_inputs_and_names_distinct(self):
        second = IndexedArtwork(2, 1, (PHOTO.palette[2], PHOTO.palette[3], PHOTO.palette[0]), bytes((2, 1)))
        with TemporaryDirectory() as work:
            folder = Path(work)
            first_path, second_path = folder / "first" / "Schild.bmp", folder / "second" / "Schild.png"
            for p in (first_path, second_path):
                p.parent.mkdir()
            first_path.write_bytes(PHOTO.bmp())
            src = Image.frombytes("P", (second.width, second.height), second.indices)
            src.putpalette([v for color in second.palette for v in color])
            src.save(second_path, bits=2)
            before = first_path.read_bytes(), second_path.read_bytes()
            originals = tuple(map(read_indexed_artwork, before))
            caption, preview, output = review_palette_swap([str(first_path), str(second_path)], 1, 2)
            self.assertIn("2 Bildern", caption)
            self.assertEqual(preview.tobytes(), PHOTO.preview().tobytes())
            self.assertEqual(Path(output).suffix, ".zip")
            results = Path(output).read_bytes()
            self.addCleanup(Path(output).unlink)
            with ZipFile(BytesIO(results)) as z:
                self.assertEqual(z.namelist(), ["1-Schild.bmp", "2-Schild.bmp"])
                decoded = [read_indexed_artwork(z.read(name)) for name in z.namelist()]
                self.assertEqual(decoded, [swap_palette_slots(a, 1, 2) for a in originals])
                self.assertEqual([a.preview().tobytes() for a in decoded],
                                 [a.preview().tobytes() for a in originals])
            self.assertEqual((first_path.read_bytes(), second_path.read_bytes()), before)
            _, _, again = review_palette_swap([str(first_path), str(second_path)], 1, 2)
            self.addCleanup(Path(again).unlink)
            self.assertEqual(Path(again).read_bytes(), results)

    def test_batch_names_the_invalid_image_instead_of_producing_partial_results(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            source, invalid = folder / "stimmt.bmp", folder / "zu-wenige.bmp"
            source.write_bytes(PHOTO.bmp())
            invalid.write_bytes(SWATCHES.bmp())
            with self.assertRaisesRegex(ValueError, "zu-wenige[.]bmp.*Palettenplätze"):
                review_palette_swap([str(source), str(invalid)], 1, 2)
            self.assertEqual(source.read_bytes(), PHOTO.bmp())

    def test_only_the_swap_click_writes_the_last_download(self):
        try:
            import gradio as gr
        except ImportError:
            self.skipTest("Gradio ist für den Formularvertrag erforderlich")
        from adventure_studio.studio_indexed_palette_controls import build_indexed_palette_controls
        with gr.Blocks() as app:
            build_indexed_palette_controls(gr)
        writers = [f for f in app.fns.values()
                   if any(getattr(component, "elem_id", None) == "native-palette-swap-output"
                          for component in f.outputs)]
        self.assertEqual(len(writers), 1)
        self.assertEqual({component.elem_id for component in writers[0].inputs}, {
            "native-palette-swap-source", "native-palette-swap-first", "native-palette-swap-second",
        })

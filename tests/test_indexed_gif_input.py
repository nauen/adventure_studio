"""Proposed indexed GIF first-frame input for the existing palette tools."""
from io import BytesIO
from unittest import TestCase

from PIL import Image

from adventure_studio.studio_indexed_palette import read_indexed_artwork, swap_palette_slots
from test_studio_indexed_palette import COLORS, PHOTO


class IndexedGifFirstFrameTest(TestCase):
    def test_opaque_first_frame_retains_slots_even_when_rgb_values_match(self):
        image = Image.frombytes("P", (PHOTO.width, PHOTO.height), PHOTO.indices)
        image.putpalette([part for color in COLORS for part in color])
        alternate = Image.frombytes("P", image.size, bytes(reversed(PHOTO.indices)))
        alternate.putpalette(image.getpalette())
        data = BytesIO()
        image.save(data, format="GIF", save_all=True, append_images=[alternate], optimize=False)
        # Verify the generated fixture genuinely has two distinct frames and
        # the two equal RGBs were not collapsed by the fixture writer.
        data.seek(0)
        with Image.open(data) as gif:
            self.assertEqual(gif.n_frames, 2)
            self.assertEqual(gif.tobytes(), PHOTO.indices)
            self.assertEqual(gif.getpalette()[:12], image.getpalette()[:12])
        decoded = read_indexed_artwork(data.getvalue())
        self.assertEqual((decoded.width, decoded.height), image.size)
        self.assertEqual(decoded.indices, PHOTO.indices)
        self.assertEqual(decoded.palette[:len(COLORS)], COLORS)
        swapped = swap_palette_slots(decoded, 1, 2)
        self.assertEqual(swapped.indices, bytes((2, 3, 1, 0, 1, 2)))
        self.assertEqual(swapped.preview().tobytes(), PHOTO.preview().tobytes())

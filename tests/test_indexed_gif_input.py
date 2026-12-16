from io import BytesIO
import unittest

from PIL import Image

from adventure_studio.studio_indexed_palette import read_indexed_artwork, swap_palette_slots


def gif(*frames, palette=(0, 0, 0, 221, 12, 22, 12, 38, 97, 12, 38, 97), **options):
    images = []
    for frame in frames:
        image = Image.frombytes("P", (len(frame), 1), frame)
        image.putpalette(palette)
        images.append(image)
    output = BytesIO()
    images[0].save(output, "GIF", optimize=False, save_all=len(images) > 1,
                   append_images=images[1:], **options)
    return output.getvalue()


class IndexedGIFTest(unittest.TestCase):
    def test_only_first_frame_and_duplicate_rgb_slots_stay_distinct(self):
        indices = bytes((0, 1, 2, 3))
        data = gif(indices, bytes((1, 0, 3, 2)), duration=100)
        with Image.open(BytesIO(data)) as original:
            self.assertEqual(original.n_frames, 2)
        artwork = read_indexed_artwork(data)
        self.assertEqual(artwork.indices, indices)
        self.assertEqual(artwork.palette[:4], ((0, 0, 0), (221, 12, 22), (12, 38, 97), (12, 38, 97)))
        swapped = read_indexed_artwork(swap_palette_slots(artwork, 1, 2).bmp())
        self.assertEqual(swapped.indices, bytes((0, 2, 1, 3)))
        self.assertEqual(swapped.preview().tobytes(), artwork.preview().tobytes())

    def test_used_transparency_cannot_be_flattened_silently(self):
        with self.assertRaisesRegex(ValueError, "BMP-Ausgabe unterstützt keine Transparenz"):
            read_indexed_artwork(gif(bytes((0, 1, 3)), transparency=3))

    def test_unused_transparency_does_not_change_the_opaque_pixels(self):
        indices = bytes((0, 1, 2))
        self.assertEqual(read_indexed_artwork(gif(indices, transparency=3)).indices, indices)

    def test_grayscale_gif87a_preserves_the_original_table_size(self):
        indices = bytes((0, 1, 2))
        data = gif(indices, palette=tuple(i for i in range(4) for _ in range(3)))
        self.assertTrue(data.startswith(b"GIF87a"))
        artwork = read_indexed_artwork(data)
        self.assertEqual(artwork.indices, indices)
        self.assertEqual(artwork.palette, tuple((i, i, i) for i in range(4)))

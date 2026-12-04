from io import BytesIO
from struct import pack
import unittest

from PIL import Image

from adventure_studio.scumm_zplane_decode import decode_zplane


def block(tag, offsets, strips=b""):
    payload = b"".join(pack("<H", offset) for offset in offsets) + strips
    return tag + pack(">I", 8 + len(payload)) + payload


class MaskDecodeTest(unittest.TestCase):
    def test_fill_literal_and_empty_columns_in_exact_pixel_order(self):
        data = block(b"ZP01", [14, 16, 0], bytes((0x82, 0x80, 2, 0x01, 0xff)))
        decoded = decode_zplane(data, 24, 2)
        self.assertEqual((decoded.width, decoded.height, decoded.index), (24, 2, 1))
        self.assertEqual({i for i, pixel in enumerate(decoded.pixels) if pixel},
                         {0, 15, 24, *range(32, 40)})
        for output in (decoded.bmp(), decoded.png()):
            with Image.open(BytesIO(output)) as review:
                self.assertEqual(review.convert("L").tobytes(),
                                 bytes(255 * pix for pix in decoded.pixels))

    def test_shared_offsets_and_zero_count_legacy_run(self):
        data = block(b"ZP09", (12, 12), bytes((0x80, 1)))
        decoded = decode_zplane(data, 16, 255)
        self.assertEqual(decoded.index, 9)
        self.assertTrue(all(decoded.pixels[7::8]))
        self.assertEqual(decoded.pixels.count(1), 510)

    def test_corrupt_chunk_cannot_read_other_bytes_or_expand_unbounded(self):
        for invalid, match in (
                (block(b"ZP01", [9], b"\x81\xff"), "außerhalb"),
                (block(b"ZP01", [10], b"\x81"), "Wert"),
                (block(b"ZP01", [10], b"\x02\xff"), "unvollständig"),
                (block(b"SMAP", [0]), "ZP00"),
                (block(b"ZP01", [0]) + b"\x00", "Chunk-Länge")):
            with self.subTest(data=invalid), self.assertRaisesRegex(ValueError, match):
                decode_zplane(invalid, 8, 2)
        with self.assertRaisesRegex(ValueError, "Vielfaches"):
            decode_zplane(b"", 7, 1)
        with self.assertRaisesRegex(ValueError, "Speicherbudget"):
            decode_zplane(b"", 65528, 65535)

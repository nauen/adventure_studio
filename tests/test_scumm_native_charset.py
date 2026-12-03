import struct
import unittest

from adventure_studio.scumm_native_charset import parse_scummc_charset


def charset(bpp=2, pixels=b"\x1b\x90", metrics=(3, 2, 255, 254), second=0):
    """Minimal layout emitted by ScummC char -ochar, with a sparse first slot."""
    palette = bytes(range(1, 16))
    font = struct.pack("<BBHII", bpp, 8, 2, 0, second or 12) + bytes(metrics) + pixels
    payload = struct.pack("<IH", 6 + len(palette) + len(font) - 15, 0x0363) + palette + font
    return b"CHAR" + struct.pack(">I", 8 + len(payload)) + payload


class NativeCharsetTest(unittest.TestCase):
    def test_reads_sparse_slot_signed_offsets_and_unaligned_rows(self):
        actual = parse_scummc_charset(charset())
        self.assertEqual((actual.bits_per_pixel, actual.height, actual.palette), (2, 8, tuple(range(1, 16))))
        self.assertIsNone(actual.glyphs[0])
        glyph = actual.glyphs[1]
        self.assertEqual((glyph.width, glyph.height, glyph.x_offset, glyph.y_offset), (3, 2, -1, -2))
        self.assertEqual(glyph.pixels, bytes([0, 1, 2, 3, 2, 1]))

    def test_reads_additional_packed_depths(self):
        for bpp, bits, expected in ((1, b"\xA4", [1, 0, 1, 0, 0, 1]),
                                    (4, b"\x01\x2f\x8e", [0, 1, 2, 15, 8, 14])):
            with self.subTest(bpp=bpp):
                self.assertEqual(parse_scummc_charset(charset(bpp,bits)).glyphs[1].pixels, bytes(expected))

    def test_rejects_malformed_file_before_preview(self):
        for blob, error in ((b"ANIM"+charset()[4:], "CHAR"),
                            (charset()[:-1], "Länge"),
                            (charset(8), "Farbtiefe"),
                            (charset(second=8), "Offset"),
                            (charset(pixels=b"\x00"), "Bilddaten"),
                            (charset(metrics=(0, 2, 0, 0)), "Bildmaße")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                parse_scummc_charset(blob)

    def test_rejects_partial_overlap_but_preserves_legitimate_shared_glyph(self):
        shared = bytearray(charset())
        shared[33:37] = struct.pack("<I", 12)
        a, b = parse_scummc_charset(bytes(shared)).glyphs
        self.assertIs(a, b)
        overlap = bytearray(charset(pixels=b"\x1b\x90\x01\x01\x00\x00\x00"))
        overlap[33:37] = struct.pack("<I", 15)
        overlap[44] = 1  # shared byte is a valid width for the overlapping record
        overlap[45] = 1
        with self.assertRaisesRegex(ValueError, "überlappen"):
            parse_scummc_charset(bytes(overlap))

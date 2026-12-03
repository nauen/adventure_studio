"""Read the distinct boxedit/linked-room layouts without altering source data."""
from struct import pack
import unittest

from adventure_studio import scumm_assets


def block(tag, payload):
    return tag + pack(">I", 8 + len(payload)) + payload


ZERO = pack("<8hBBH", *([-32000] * 8), 0, 0, 255)
LEFT = pack("<8hBBH", -8, 70, 40, 70, 40, 143, -8, 143, 1, 0x88, 0x8002)
RIGHT = pack("<8hBBH", 40, 70, 200, 70, 200, 143, 40, 143, 0, 0x40, 224)
ROUTES = bytes((0, 0, 0, 255, 1, 1, 1, 2, 2, 2, 255, 1, 1, 1, 2, 2, 2, 255))
SCALES = pack("<16H", 0, 0, 0, 0, 80, 71, 240, 150, 70, 90, 200, 130, 0, 0, 0, 0)
NAMED = block(b"boxd", bytes((4,)) + b"L\xf6ft" + LEFT + bytes((0,)) + RIGHT)
NATIVE = block(b"BOXD", pack("<H", 3) + ZERO + LEFT + RIGHT)


class BoxEditIOTests(unittest.TestCase):
    def parser(self):
        try:
            from adventure_studio import scumm_boxedit_io
        except ImportError:
            self.fail("Studio cannot read boxedit resource files")
        return scumm_boxedit_io

    def test_editor_file_keeps_names_mask_raw_flags_and_scales(self):
        payload = NAMED + block(b"BOXM", b"\xff" + ROUTES) + block(b"SCAL", SCALES)
        result = self.parser().read_boxedit(payload)
        self.assertEqual(result.variant, "boxd")
        self.assertIsNone(result.reserved_zero)
        self.assertEqual([box.name for box in result.boxes], [b"L\xf6ft", b""])
        self.assertEqual(result.boxes[0].corners[0], (-8, 70))
        self.assertEqual((result.boxes[0].mask, result.boxes[0].flags, result.boxes[0].scale_word),
                         (1, 0x88, 0x8002))
        self.assertEqual(result.matrix, ((0, None, None), (None, 1, 2), (None, 1, 2)))
        self.assertEqual(result.matrix_bytes, b"\xff" + ROUTES)
        self.assertEqual(result.scale_bytes, SCALES)
        self.assertTrue(result.compiler_bundle)

    def test_linked_boxd_reserves_zero_and_does_not_invent_routes(self):
        result = self.parser().read_boxedit(NATIVE)
        self.assertEqual(result.variant, "BOXD")
        self.assertEqual(result.reserved_zero, ZERO)
        self.assertEqual([b.name for b in result.boxes], [b"", b""])
        self.assertIsNone(result.matrix)
        self.assertIsNone(result.scale_bytes)
        self.assertFalse(result.compiler_bundle)

    def test_studio_and_scummvm_marker_layout_have_same_matrix(self):
        parser = self.parser()
        native = parser.read_boxedit(NATIVE + block(b"BOXM", ROUTES))
        editor = parser.read_boxedit(NAMED + block(b"BOXM", b"\xff" + ROUTES))
        self.assertEqual(native.matrix, editor.matrix)
        self.assertNotEqual(native.matrix_bytes, editor.matrix_bytes)
        self.assertFalse(editor.compiler_bundle)

    def test_empty_original_zero_row_is_not_mistaken_for_marker(self):
        # The engine consumes an optional marker first; a second FF starts
        # an actually empty row at that point. Three rows must follow.
        data = bytes((255, 255, 1, 1, 1, 255, 2, 2, 2, 255))
        rr = self.parser().read_boxedit(NAMED + block(b"BOXM", data))
        self.assertEqual(rr.matrix[0], (None, None, None))
        self.assertEqual(rr.matrix[1], (None, 1, None))

    def test_standalone_scal_does_not_alter_or_invent_boxes(self):
        result = self.parser().read_boxedit(block(b"SCAL", SCALES))
        self.assertEqual(result.variant, "SCAL")
        self.assertEqual(result.boxes, ())
        self.assertEqual(result.scale_bytes, SCALES)
        self.assertFalse(result.compiler_bundle)

    def test_bad_lengths_invalid_routes_and_extra_blocks_rejected(self):
        parser = self.parser()
        for bad in (NAMED[:-1], block(b"BOXD", pack("<H", 8) + ZERO + LEFT),
                    NAMED + block(b"BOXM", bytes((0, 0, 40)) + ROUTES),
                    NAMED + block(b"SCAL", SCALES[:-1]),
                    NAMED + block(b"SCAL", SCALES) + block(b"SCAL", SCALES),
                    NAMED + block(b"JUNK", b"aa")):
            with self.subTest(data=bad[:12]), self.assertRaises(ValueError):
                parser.read_boxedit(bad)

    def test_overlapping_native_ranges_keep_last_match_and_source_bytes(self):
        suffix = bytes((0, 0, 1)) + ROUTES
        result = self.parser().read_boxedit(NAMED + block(b"BOXM", suffix))
        self.assertEqual(result.matrix[0][0], 0)
        self.assertEqual(result.matrix_bytes, suffix)

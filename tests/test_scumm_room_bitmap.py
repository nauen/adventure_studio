"""Decode known ScummC strip commands without changing palette indices."""
import struct
from unittest import TestCase

from adventure_studio.scumm_room_bitmap import decode_room_strips


def smap(*strips):
    first = 8 + 4 * len(strips)
    offsets = b"".join(struct.pack("<I", first + sum(map(len, strips[:i])))
                       for i in range(len(strips)))
    payload = offsets + b"".join(strips)
    return b"SMAP" + struct.pack(">I", 8 + len(payload)) + payload


def strip(codec, first, *tokens):
    value = size = 0
    for bits, width in tokens:
        value |= bits << size
        size += width
    return bytes((codec, first)) + value.to_bytes((size + 7) // 8, "little")


class RoomBitmapTests(TestCase):
    def test_horizontal_and_vertical_basic_codecs_preserve_exact_indices(self):
        # 0: copy the previous color; 1,1,0: use running delta;
        # 1,1,1: reverse the running delta, initially -1.
        commands = ((3, 3), (7, 3), (0, 13))
        h = strip(24, 5, *commands)
        v = strip(14, 5, *commands)
        pixels = decode_room_strips(smap(h, v), 16, 2)
        self.assertEqual(pixels, bytes([5,4,5,5,5,5,5,5, 5,5,5,5,5,5,5,5,
                                        5,5,5,5,5,5,5,5, 4,5,5,5,5,5,5,5]))

    def test_complex_commands_read_literal_delta_and_run_across_rows(self):
        commands = ((1, 2), (9, 4), (3, 2), (5, 3), (3, 2), (4, 3), (13, 8))
        self.assertEqual(decode_room_strips(smap(strip(104, 7, *commands)), 8, 2),
                         bytes([7, 9] + [10] * 14))
        self.assertEqual(decode_room_strips(smap(strip(64, 7, *commands[:4], (0, 5))), 8, 1),
                         bytes([7, 9] + [10] * 6))

    def test_malformed_data_never_reads_into_the_next_strip(self):
        short = strip(104, 7, (3, 2), (4, 3))
        with self.assertRaisesRegex(ValueError, "abgeschnitten"):
            decode_room_strips(smap(short, strip(24, 1, (0, 7))), 16, 1)
        with self.assertRaisesRegex(ValueError, "Lauflänge"):
            decode_room_strips(smap(strip(104, 7, (3, 2), (4, 3), (100, 8))), 8, 1)
        with self.assertRaisesRegex(ValueError, "Codec"):
            decode_room_strips(smap(strip(84, 7, (0, 7))), 8, 1)

    def test_selected_room_png_uses_first_palette_and_keeps_equal_colors_at_distinct_indices(self):
        from pathlib import Path
        from PIL import Image
        from adventure_studio.scumm_export_inspection import ExportResource
        from adventure_studio.studio_export_inspection_controls import download_room_background

        def chunk(tag, payload):
            return tag + struct.pack(">I", 8 + len(payload)) + payload

        # Adjacent indices 4 and 5 intentionally have the same appearance.
        colors = bytes([11, 22, 33] * 256)
        fallback = bytes([44, 55, 66] * 256)
        offs = chunk(b"OFFS", struct.pack("<II", 16, 16 + 776))
        pals = chunk(b"PALS", chunk(b"WRAP", offs + chunk(b"APAL", colors) + chunk(b"APAL", fallback)))
        header = chunk(b"RMHD", struct.pack("<HHH", 8, 1, 0))
        data = smap(strip(24, 5, (3, 3), (0, 6)))
        image = chunk(b"RMIM", chunk(b"IM00", data))
        resources = tuple(ExportResource(2, tag, 0, True, payload)
                          for tag, payload in (("RMHD", header), ("RMIM", image), ("PALS", pals)))
        with self.assertRaisesRegex(ValueError, "RMHD"):
            download_room_background(resources, "1")
        path = Path(download_room_background(resources, "2"))
        try:
            with Image.open(path) as output:
                self.assertEqual((output.mode, output.size), ("P", (8, 1)))
                self.assertEqual(output.tobytes(), bytes([5] + [4] * 7))
                self.assertEqual(output.getpalette(), list(colors))
        finally:
            path.unlink()
            path.parent.rmdir()

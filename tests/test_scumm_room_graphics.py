"""Room graphics reuse preserves palette indices, mask pixels and scope."""

from io import BytesIO
from struct import pack
from unittest import TestCase
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_export_inspection import ExportResource
from adventure_studio.scumm_room_graphics import room_graphics_archive
from test_scumm_room_bitmap import smap, strip
from test_scumm_zplane_decode import block


def chunk(tag, payload):
    return tag + pack(">I", 8 + len(payload)) + payload


def room(number, *planes):
    palette = chunk(b"PALS", chunk(b"WRAP", chunk(b"OFFS", pack("<I", 12))
                                   + chunk(b"APAL", bytes([11, 22, 33] * 256))))
    data = smap(strip(24, 5, (3, 3), (0, 6)))
    image = chunk(b"RMIM", chunk(b"IM00", data + b"".join(planes)))
    return tuple(ExportResource(number, tag, 0, True, payload)
                 for tag, payload in (("RMHD", chunk(b"RMHD", pack("<HHH", 8, 1, 0))),
                                      ("RMIM", image), ("PALS", palette)))


class RoomGraphicsTest(TestCase):
    def test_room_assets_are_indexed_exact_and_deterministic(self):
        data = (*room(1), *room(2, block(b"ZP01", [10], bytes((129, 128))),
                                    block(b"ZP02", [10], bytes((129, 1)))))
        first = room_graphics_archive(data, 2)
        self.assertEqual(first, room_graphics_archive(data, 2))
        with ZipFile(BytesIO(first)) as bundle:
            self.assertEqual(bundle.namelist(), ["hintergrund.png", "ZP01.png", "ZP02.png"])
            with Image.open(BytesIO(bundle.read("hintergrund.png"))) as image:
                self.assertEqual(image.mode, "P")
                self.assertEqual(image.tobytes(), bytes([5] + [4] * 7))
            for name, mask in (("ZP01.png", bytes([255] + [0] * 7)),
                               ("ZP02.png", bytes([0] * 7 + [255]))):
                with Image.open(BytesIO(bundle.read(name))) as image:
                    self.assertEqual(image.tobytes(), mask)
        with ZipFile(BytesIO(room_graphics_archive(data, 1))) as other:
            self.assertEqual(other.namelist(), ["hintergrund.png"])

    def test_incomplete_or_corrupt_masks_are_not_silently_omitted(self):
        with self.assertRaisesRegex(ValueError, "lückenlos"):
            room_graphics_archive(room(1, block(b"ZP02", [0])), 1)
        with self.assertRaisesRegex(ValueError, "außerhalb"):
            room_graphics_archive(room(1, block(b"ZP01", [9], b"\x81\xff")), 1)

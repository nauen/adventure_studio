"""Native uppercase BOXD assets must not create another reserved entry at link time."""
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source, write_room_sources
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_walkbox_exchange import (
    apply_room_walkbox_exchange, export_room_walkbox_exchange, preview_room_walkbox_exchange,
)

from test_scumm_boxedit_io import block, ROUTES, SCALES
from test_studio_walkbox_exchange import box, source


def extracted():
    # The geometry is the real room shape, while box zero deliberately has a
    # non-default word. Re-encoding as a named bundle would overwrite it.
    reserved = pack("<8hBBH", *([-32000] * 8), 0, 0, 177)
    native = pack("<H", 3) + reserved
    for polygon in (box(24, 100), box(100, 200)):
        native += pack("<8hBBH", *(v for point in polygon.corners for v in point), 0, 0, 255)
    return block(b"BOXD", native) + block(b"SCAL", SCALES) + block(b"BOXM", ROUTES)


class NativeWalkboxExchangeTests(unittest.TestCase):
    def adopt(self):
        raw = source()
        payload = extracted()
        try:
            preview = preview_room_walkbox_exchange(raw, "Harbor", payload)
        except ValueError as error:
            self.fail(f"Studio cannot adopt an extracted uppercase room resource: {error}")
        return apply_room_walkbox_exchange(raw, "Harbor", preview)

    def test_project_and_user_download_keep_the_reserved_bytes_and_native_order(self):
        edited = self.adopt()
        exported = export_room_walkbox_exchange(edited, "Harbor")
        self.assertEqual(exported, extracted())
        self.assertEqual(read_boxedit(exported).reserved_zero[-2:], pack("<H", 177))
        self.assertEqual(parse_document(edited).rooms[0].walkboxes[0].corners[0], (24, 80))

    def test_scummc_gets_separate_native_blocks_and_no_implicit_box_zero(self):
        room = parse_document(self.adopt()).rooms[0]
        code = scummc_room_source(room)
        self.assertIn('boxd = "Harbor.box";', code)
        self.assertIn('boxm = "Harbor.boxm";', code)
        self.assertIn('scal = "Harbor.scal";', code)
        with TemporaryDirectory() as work:
            folder = Path(work)
            write_room_sources(room, folder)
            layout = read_boxedit((folder / "Harbor.box").read_bytes()
                                  + (folder / "Harbor.boxm").read_bytes()
                                  + (folder / "Harbor.scal").read_bytes())
            expected = read_boxedit(extracted())
            self.assertEqual(layout.boxes, expected.boxes)
            self.assertEqual(layout.reserved_zero, expected.reserved_zero)
            self.assertEqual(layout.scale_bytes, expected.scale_bytes)
            self.assertEqual(layout.matrix_bytes, expected.matrix_bytes)

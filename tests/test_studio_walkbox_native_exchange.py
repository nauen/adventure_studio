"""Native uppercase BOXD assets must not create another reserved entry at link time."""
from dataclasses import replace
import json
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source, write_room_sources
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import canonical_json, parse_document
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


    def test_editing_room_data_reuses_reserved_bytes_not_old_geometry(self):
        raw = self.adopt()
        document = parse_document(raw)
        harbor = document.rooms[0]
        first, second = harbor.walkboxes
        edited = replace(harbor, walkboxes=(replace(first, flags=0x08), second))
        raw = canonical_json(replace(document, rooms=(edited, *document.rooms[1:])))
        result = read_boxedit(export_room_walkbox_exchange(raw, "Harbor"))
        self.assertEqual(result.boxes[0].flags, 0x08)
        self.assertEqual(result.reserved_zero, read_boxedit(extracted()).reserved_zero)
        self.assertEqual(result.trailing_order, (b"SCAL", b"BOXM"))

    def test_original_negative_geometry_is_not_silently_clipped(self):
        raw = source()
        initial = read_boxedit(extracted())
        first, second = initial.boxes
        changed = replace(first, corners=((-8, 80), (100, 80), (100, 145), (-8, 145)))
        from adventure_studio.scumm_boxedit_io import write_boxedit
        payload = write_boxedit(replace(initial, boxes=(changed, second)))
        preview = preview_room_walkbox_exchange(raw, "Harbor", payload)
        adopted = apply_room_walkbox_exchange(raw, "Harbor", preview)
        self.assertEqual(export_room_walkbox_exchange(adopted, "Harbor"), payload)

    def test_invalid_layout_and_missing_route_block_are_rejected(self):
        raw = self.adopt()
        malformed = json.loads(raw)
        malformed["rooms"][0]["native_boxedit"]["trailing_order"] = ["SCAL", "SCAL"]
        with self.assertRaisesRegex(ValueError, "Reihenfolge"):
            parse_document(json.dumps(malformed))
        truncated = extracted().split(b"BOXM")[0]
        with self.assertRaisesRegex(ValueError, "BOXM.*SCAL"):
            preview_room_walkbox_exchange(raw, "Harbor", truncated)

    def test_replacing_with_named_bundle_removes_original_only_metadata(self):
        from test_studio_walkbox_exchange import payload
        raw = self.adopt()
        preview = preview_room_walkbox_exchange(raw, "Harbor", payload())
        named = apply_room_walkbox_exchange(raw, "Harbor", preview)
        self.assertNotIn('"native_boxedit":', named)
        self.assertEqual(export_room_walkbox_exchange(named, "Harbor"), payload())


    def test_combined_lighthouse_save_preserves_original_layout_and_compressed_routes(self):
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from examples.build_lighthouse import EXAMPLE, author_project
        from test_studio_walkbox_exchange import payload

        with TemporaryDirectory() as work:
            folder = Path(work)
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(encoding="utf-8"), folder))
            for data in (extracted(), payload()):
                with self.subTest(variant=data[:4]):
                    preview = preview_room_walkbox_exchange(raw, "Workshop", data)
                    edited = apply_room_walkbox_exchange(raw, "Workshop", preview)
                    combined = canonical_studio_project(story, edited)
                    read_story, reopened = parse_studio_project(combined)
                    self.assertEqual(read_story, story)
                    self.assertEqual(export_room_walkbox_exchange(reopened, "Workshop"), data)

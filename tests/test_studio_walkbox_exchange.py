"""Studio room exchange keeps active geometry, gates and native file bytes coherent."""
from dataclasses import replace
from struct import pack
import unittest

from adventure_studio.scumm_assets import (Walkbox, _native_box_file,
                                           destination_fixture, scrolling_fixture)
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document

from test_scumm_boxedit_io import block, SCALES


def box(x1, x2):
    return Walkbox(((x1, 80), (x2, 80), (x2, 145), (x1, 145)))


def source(gated=False):
    harbor = scrolling_fixture()
    harbor = replace(harbor, walkboxes=(box(20, 100), box(100, 200)),
                     box_routes=((0, None, None), (None, 1, 2), (None, 1, 2)))
    if gated:
        door = replace(harbor.hotspots[1], exit_destination=None)
        rule = replace(harbor.use_rules[0], unlock_walkbox=2, reversible_walkbox=True)
        harbor = replace(harbor, hotspots=(harbor.hotspots[0], door), use_rules=(rule,))
    return canonical_json(GameDocument("Boxes", (harbor, destination_fixture())))


def payload(left=20, middle=100, flags=0):
    first, second = box(left, middle), box(middle, 200)
    names = (b"L\xf6ft", b"Landing")
    boxd = bytearray()
    for name, rec, flag in zip(names, (first, second), (0, flags)):
        boxd.extend(bytes((len(name),)) + name)
        boxd.extend(pack("<8hBBH", *(v for point in rec.corners for v in point), 0, flag, 255))
    # A redundant range and marker must not be discarded on re-export.
    routes = bytes((255, 0, 0, 1, 0, 0, 0, 255, 1, 1, 1, 2, 2, 2,
                    255, 1, 1, 1, 2, 2, 2, 255))
    return block(b"boxd", bytes(boxd)) + block(b"BOXM", routes) + block(b"SCAL", SCALES)


class WalkboxExchangeTests(unittest.TestCase):
    def module(self):
        try:
            from adventure_studio import studio_walkbox_exchange
        except ImportError:
            self.fail("Studio cannot preview or apply walkbox resources")
        return studio_walkbox_exchange

    def test_preview_apply_save_reopen_and_reexport_original_room_payload(self):
        exchange = self.module()
        raw = source()
        before = parse_document(raw)
        data = payload(left=24)
        preview = exchange.preview_room_walkbox_exchange(raw, "Harbor", data)
        self.assertEqual((preview.room_name, preview.original_count, preview.imported_count),
                         ("Harbor", 2, 2))
        self.assertEqual(preview.changed_boxes, (1,))
        edited = exchange.apply_room_walkbox_exchange(raw, "Harbor", preview)
        saved = parse_document(edited)
        self.assertEqual(saved.rooms[1], before.rooms[1])
        self.assertEqual(saved.rooms[0].walkboxes[0].corners[0], (24, 80))
        self.assertEqual(saved.rooms[0].walkboxes[0].name_bytes, b"L\xf6ft")
        self.assertEqual(canonical_json(saved), edited)
        self.assertEqual(exchange.export_room_walkbox_exchange(edited, "Harbor"), data)

    def test_scal_alone_leaves_geometry_and_routes_as_they_were(self):
        exchange = self.module()
        raw = source()
        old = parse_document(raw).rooms[0]
        preview = exchange.preview_room_walkbox_exchange(raw, "Harbor", block(b"SCAL", SCALES))
        self.assertEqual(preview.changed_boxes, ())
        edited = exchange.apply_room_walkbox_exchange(raw, "Harbor", preview)
        self.assertEqual(parse_document(edited).rooms[0], replace(old, scale_slots=SCALES))
        self.assertEqual(exchange.export_room_walkbox_exchange(edited, "Harbor", scale_only=True),
                         block(b"SCAL", SCALES))

    def test_wrong_room_and_stale_preview_cannot_overwrite_saved_state(self):
        exchange = self.module()
        raw = source()
        preview = exchange.preview_room_walkbox_exchange(raw, "Harbor", payload(left=24))
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            exchange.apply_room_walkbox_exchange(raw, "Cellar", preview)
        change = exchange.preview_room_walkbox_exchange(raw, "Harbor", block(b"SCAL", SCALES))
        edited = exchange.apply_room_walkbox_exchange(raw, "Harbor", change)
        with self.assertRaisesRegex(ValueError, "Vorschau"):
            exchange.apply_room_walkbox_exchange(edited, "Harbor", preview)

    def test_gate_requires_same_bound_box_and_no_new_static_conflict(self):
        exchange = self.module()
        raw = source(gated=True)
        for data in (payload(middle=108), payload(flags=0x40), payload(flags=0x80)):
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, "Door"):
                exchange.preview_room_walkbox_exchange(raw, "Harbor", data)
        safe = exchange.preview_room_walkbox_exchange(raw, "Harbor", payload(left=24))
        edited = exchange.apply_room_walkbox_exchange(raw, "Harbor", safe)
        self.assertEqual(parse_document(edited).rooms[0].use_rules, parse_document(raw).rooms[0].use_rules)

    def test_route_changes_discard_stale_compressed_bytes_not_live_matrix(self):
        exchange = self.module()
        raw = source()
        preview = exchange.preview_room_walkbox_exchange(raw, "Harbor", payload())
        edited = exchange.apply_room_walkbox_exchange(raw, "Harbor", preview)
        saved = parse_document(edited)
        room = saved.rooms[0]
        matrix = ((None, None, None), (None, 1, None), (None, None, 2))
        changed = replace(saved, rooms=(replace(room, box_routes=matrix), saved.rooms[1]))
        reopened = parse_document(canonical_json(changed))
        self.assertIsNone(reopened.rooms[0].box_matrix_bytes)
        from adventure_studio.scumm_boxedit_io import read_boxedit
        self.assertEqual(read_boxedit(_native_box_file(reopened.rooms[0])).matrix, matrix)

    def test_file_shape_is_explicit_and_legacy_properties_stay_optional(self):
        exchange = self.module()
        raw = source()
        self.assertNotIn('"name_bytes":', raw)
        self.assertNotIn('"box_matrix_bytes":', raw)
        with self.assertRaisesRegex(ValueError, "BOXM.*SCAL"):
            exchange.preview_room_walkbox_exchange(raw, "Harbor", payload().split(b"BOXM")[0])

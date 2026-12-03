"""Authoring names retain encoded boxd bytes and do not change native walk geometry."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import _native_box_file
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_walkbox_exchange import apply_room_walkbox_exchange, preview_room_walkbox_exchange

from test_studio_walkbox_exchange import payload, source
from test_studio_walkbox_native_exchange import extracted


class WalkboxNamingTests(unittest.TestCase):
    def module(self):
        try:
            from adventure_studio import studio_walkbox_naming
        except ImportError:
            self.fail("Studio cannot name an individual saved Walkbox")
        return studio_walkbox_naming

    def test_exact_name_bytes_are_stored_without_changing_other_room_data(self):
        m = self.module()
        raw = source()
        initial = parse_document(raw)
        rename = m.name_room_walkbox(raw, "Harbor", 2, "Südgang")
        after = parse_document(rename)
        first, second = initial.rooms[0].walkboxes
        self.assertEqual(after.rooms, (replace(initial.rooms[0], walkboxes=(
            first, replace(second, name_bytes="Südgang".encode("utf-8")))), *initial.rooms[1:]))
        self.assertEqual(read_boxedit(_native_box_file(after.rooms[0])).boxes[1].name,
                         "Südgang".encode("utf-8"))
        self.assertEqual(m.name_room_walkbox(rename, "Harbor", 2, ""), raw)

    def test_original_non_utf8_names_have_a_safe_preview_and_need_explicit_edit(self):
        m = self.module()
        raw = source()
        raw = apply_room_walkbox_exchange(raw, "Harbor", preview_room_walkbox_exchange(raw, "Harbor", payload()))
        stored = m.room_walkbox_name(raw, "Harbor", 1)
        self.assertIsNone(stored.text)
        self.assertEqual(stored.raw_name, b"L\xf6ft")
        self.assertEqual(m.room_walkbox_name(raw, "Harbor", 2).text, "Landing")
        self.assertEqual(read_boxedit(_native_box_file(parse_document(raw).rooms[0])).boxes[0].name, b"L\xf6ft")

    def test_extracted_boxes_keep_their_original_layout_and_incompatible_names_fail(self):
        m = self.module()
        raw = source()
        named = m.name_room_walkbox(raw, "Harbor", 1, "Lower")
        for bad in ("Lower", "Harbor", "Door", "x\x00y", "ü" * 128):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                m.name_room_walkbox(named, "Harbor", 2, bad)
        native = apply_room_walkbox_exchange(raw, "Harbor", preview_room_walkbox_exchange(raw, "Harbor", extracted()))
        self.assertFalse(m.room_walkbox_name(native, "Harbor", 1).supports_name)
        with self.assertRaisesRegex(ValueError, "BOXD"):
            m.name_room_walkbox(native, "Harbor", 1, "Lower")


    def test_ui_rejects_stale_geometry_even_when_both_selected_names_are_empty(self):
        from adventure_studio.studio_walkbox_naming_controls import load_name_selection, apply_name_selection
        from adventure_studio.scumm_project import canonical_json
        raw = source()
        loaded = load_name_selection(raw, "Harbor", 1.0)
        doc = parse_document(raw)
        room = doc.rooms[0]
        changed = canonical_json(replace(doc, rooms=(replace(room,
                    walkboxes=(room.walkboxes[1], room.walkboxes[0])), *doc.rooms[1:])))
        with self.assertRaisesRegex(ValueError, "aktuelle Walkbox"):
            apply_name_selection(changed, "Harbor", 1, "Vestibule", loaded)
        renamed = apply_name_selection(raw, "Harbor", 1, "Vestibule", loaded)
        self.assertEqual(load_name_selection(renamed, "Harbor", 1).text, "Vestibule")

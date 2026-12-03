"""boxedit's five flag controls preserve the rest of the authored BOXD byte."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import _native_box_file
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio import studio_walkbox_lifecycle

from test_walkbox_removal import source


class WalkboxFlagsTests(unittest.TestCase):
    def edit(self, *args):
        operation = getattr(studio_walkbox_lifecycle, "author_room_walkbox_flag", None)
        self.assertIsNotNone(operation, "Studio cannot author a selected BOXD flag")
        return operation(*args)

    def test_explicit_bit_roundtrips_without_rewriting_anything_else(self):
        cases = (("x_flip", 0x08), ("y_flip", 0x10), ("player_or_scale", 0x20),
                 ("locked", 0x40), ("invisible", 0x80))
        document = parse_document(source())
        harbor = document.rooms[0]
        old_box = replace(harbor.walkboxes[1], flags=3, scale=170)
        harbor = replace(harbor, walkboxes=(harbor.walkboxes[0], old_box, *harbor.walkboxes[2:]))
        raw = canonical_json(replace(document, rooms=(harbor, document.rooms[1])))
        index = 2
        # boxd chunk header (8), first named entry (21), empty name (1),
        # four XY pairs (16) and mask (1) before the selected flags byte.
        flag_offset = 8 + 21 + 1 + 16 + 1
        before = _native_box_file(harbor)
        for key, bit in cases:
            with self.subTest(key=key):
                edited = self.edit(raw, "Harbor", index, key, True)
                after = parse_document(edited)
                expected = replace(harbor, walkboxes=(
                    harbor.walkboxes[0], replace(old_box, flags=3 | bit), *harbor.walkboxes[2:]))
                self.assertEqual(after.rooms, (expected, document.rooms[1]))
                self.assertEqual(_native_box_file(after.rooms[0]),
                                 before[:flag_offset] + bytes((3 | bit,)) + before[flag_offset + 1:])
                self.assertEqual(self.edit(edited, "Harbor", index, key, True), edited)
                self.assertEqual(self.edit(edited, "Harbor", index, key, False), raw)

    def test_gate_conflict_names_dependency_and_does_not_touch_other_bits(self):
        document = parse_document(source())
        harbor = document.rooms[0]
        door = replace(harbor.hotspots[1], exit_destination=None)
        rule = replace(harbor.use_rules[0], unlock_walkbox=3, reversible_walkbox=True)
        room = replace(harbor, hotspots=(harbor.hotspots[0], door), use_rules=(rule,))
        raw = canonical_json(replace(document, rooms=(room, document.rooms[1])))
        for key in ("locked", "invisible"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Door"):
                self.edit(raw, "Harbor", 3, key, True)
        next_raw = self.edit(raw, "Harbor", 3, "x_flip", True)
        after = parse_document(next_raw).rooms[0]
        self.assertEqual(after.use_rules, (rule,))
        self.assertEqual(after.walkboxes[2].flags, room.walkboxes[2].flags | 8)

    def test_rejects_reserved_box_and_nonflag_values(self):
        raw = source()
        for args in ((0, "locked", True), (99, "locked", True),
                     (1, "raw", True), (1, "locked", "false"), (True, "locked", True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.edit(raw, "Harbor", *args)

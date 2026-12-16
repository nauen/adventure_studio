from dataclasses import replace
from pathlib import Path
from struct import pack
from unittest import TestCase
import os

from adventure_studio.scumm_assets import ObjectImageState
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_linked_object import (
    apply_linked_object, linked_object_choices, preview_linked_object, read_linked_object,
)
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_object_initial_image import selected_room_object
from test_export_object_frames import sample_rows
from test_scumm_export_inspection import chunk


class LinkedObjectTest(TestCase):
    def test_native_signed_offsets_and_masks_pair_with_each_visible_image(self):
        obj, _, rows = sample_rows()
        data = bytearray(obj.data)
        first = chunk("ZP01", pack("<H", 10) + bytes((129, 128)))
        first_state = data.find(b"IM01")
        original_length = int.from_bytes(data[first_state + 4:first_state + 8], "big")
        data[first_state + original_length:first_state + original_length] = first
        data[first_state + 4:first_state + 8] = (original_length + len(first)).to_bytes(4, "big")
        data[12:16] = (34).to_bytes(4, "big")
        data[32:34] = pack("<H", 2)
        data[34:34] = pack("<hhhh", -5, 6, 8, 9)
        data[4:8] = len(data).to_bytes(4, "big")
        changed = replace(obj, data=bytes(data))
        appearance = read_linked_object((rows[0], changed), obj.key)
        self.assertEqual(appearance.dimensions, (8, 1))
        self.assertEqual([offset for _, _, offset in appearance.frames], [(-5, 6), (8, 9)])
        self.assertEqual(appearance.frames[0][1], (bytes((1, 0, 0, 0, 0, 0, 0, 0)),))
        self.assertEqual(appearance.frames[1][1], ())
        with self.assertRaisesRegex(ValueError, "Anlaufpunkt"):
            read_linked_object(rows, obj.key)

    def test_existing_station_export_replaces_four_images_and_walk_points_without_changing_script(self):
        folder = os.environ.get("STATION_OBJECT_WALK_ARTIFACT")
        if not folder:
            self.skipTest("original Station 7 Studio output not supplied")
        folder = Path(folder)
        rows = inspect_export(folder / "1440.zip")
        key = "room-4/room/OBIM-7"
        self.assertIn(("Wegmarke · Raum 4 · 31", key), linked_object_choices(rows))
        _, raw = parse_studio_project((folder / "seed.studio.json").read_text())
        doc, room, target = selected_room_object(raw, "Service", "WalkBeacon")
        replaced = target
        for n, _ in target.image_states():
            replaced = replaced.with_image_state(n, ObjectImageState(bytes(target.width * target.height)))
        replacement_room = replace(room, hotspots=tuple(replaced if obj is target else obj for obj in room.hotspots))
        changed = canonical_json(replace(doc, rooms=tuple(replacement_room if old is room else old for old in doc.rooms)))
        images, _, ticket = preview_linked_object(changed, "Service", "WalkBeacon", rows, key)
        self.assertEqual(len(images), 4)
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_linked_object(changed + "\n", "Service", "WalkBeacon", rows, key, ticket)
        saved = apply_linked_object(changed, "Service", "WalkBeacon", rows, key, ticket)
        parsed, imported_room, restored = selected_room_object(saved, "Service", "WalkBeacon")
        self.assertEqual(restored.image_walk_points, ((1, -64, 60), (4, 84, 60)))
        self.assertEqual(restored.indexed_sprite_states, (1, 2, 3, 4))
        self.assertEqual(restored.initial_image_state, target.initial_image_state)
        self.assertEqual((restored.x, restored.y), (target.x, target.y))
        self.assertNotEqual(restored.sprite_pixels, replaced.sprite_pixels)
        self.assertEqual(parsed.interaction_sequences, doc.interaction_sequences)
        self.assertEqual(imported_room.talk_rules, room.talk_rules)
        self.assertEqual(parse_document(saved), parsed)

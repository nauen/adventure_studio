"""Existing standalone native mask decoder and ordinary object PNG import compose."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import import_object_zplane
from adventure_studio.studio_zplane_exchange import review_zplane_exchange
from test_studio_zplane_exchange import one_pixel_mask


class NativeObjectMaskExchangeTest(unittest.TestCase):
    def test_native_block_to_open_object_mask_without_touching_room_or_closed_image(self):
        room = scrolling_fixture()
        door = next(item for item in room.hotspots if item.id == "Door")
        size = (door.width, door.height)
        raw = canonical_json(GameDocument("native_object_mask_exchange", (room, destination_fixture())))
        original = parse_document(raw)
        native = one_pixel_mask(*size)
        preview = review_zplane_exchange(raw, room.name, 1, native, *size, False)
        self.assertIsNone(preview.ticket, "A differently sized mask must not change the room")
        self.assertEqual(preview.mask.pixels, b"\x01" + bytes(size[0] * size[1] - 1))
        with TemporaryDirectory() as work:
            output = Path(work) / "ZP01.png"
            output.write_bytes(preview.mask.png())
            changed = import_object_zplane(raw, room.name, door.id, str(output), image_state=2)
        reopened = parse_document(canonical_json(parse_document(changed)))
        original_room = original.rooms[0]
        original_door = next(item for item in original_room.hotspots if item.id == door.id)
        expected = replace(original_room, hotspots=tuple(
            replace(original_door, open_object_zplane_pixels=preview.mask.pixels)
            if item.id == door.id else item for item in original_room.hotspots
        ))
        self.assertEqual(reopened, replace(original, rooms=(expected, *original.rooms[1:])))

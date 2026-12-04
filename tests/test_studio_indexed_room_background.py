from dataclasses import replace
from pathlib import Path
import unittest

from adventure_studio.palette_demo import add_water_cycle
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_indexed_palette import IndexedArtwork, swap_palette_slots
from adventure_studio.studio_indexed_room_background import (
    apply_indexed_background, prepare_indexed_background,
)
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm


def demo():
    path = Path(__file__).resolve().parents[1] / "examples" / "mini_story.json"
    return add_water_cycle(compile_story_to_scumm(parse_story_document(path.read_text())))


def image(room):
    return IndexedArtwork(room.geometry.room_width, room.geometry.room_height, room.palette, room.pixels)


class TestIndexedBackgroundWorkflow(unittest.TestCase):
    def test_roundtrip_preserves_artwork_indices_room_cycles_and_objects(self):
        original = demo()
        room = original.rooms[0]
        art = swap_palette_slots(image(room), 9, 10)
        raw = canonical_json(original)
        before = prepare_indexed_background(raw, room.name, art.bmp())
        self.assertEqual(before.changed_slots, (9, 10))
        self.assertEqual(art.preview().tobytes(), image(room).preview().tobytes())
        after_raw = apply_indexed_background(raw, room.name, art.bmp(), False, before.ticket)
        expected = replace(room, palette=art.palette, pixels=art.indices, authored_background=True)
        self.assertEqual(parse_document(after_raw), replace(original, rooms=(expected, *original.rooms[1:])))
        with self.assertRaisesRegex(ValueError, "erneut prüfen"):
            apply_indexed_background(raw, room.name, image(room).bmp(), False, before.ticket)

    def test_protects_object_colors_even_if_visual_background_matches(self):
        original = demo()
        room = original.rooms[0]
        art = swap_palette_slots(image(room), 0, 9)
        self.assertEqual(art.preview().tobytes(), image(room).preview().tobytes())
        with self.assertRaisesRegex(ValueError, "geschützte"):
            prepare_indexed_background(canonical_json(original), room.name, art.bmp())

    def test_width_growth_keeps_existing_coordinates_and_adds_only_transparent_mask_bytes(self):
        original = demo()
        room = original.rooms[0]
        from adventure_studio.scumm_assets import ZPlane
        mask = ZPlane(1, bytes([1, 0]) * (room.geometry.room_width * room.geometry.room_height // 2))
        room = replace(room, zplanes=(mask,))
        original = replace(original, rooms=(room, *original.rooms[1:]))
        w, h = room.geometry.room_width, room.geometry.room_height
        pixels = b"".join(room.pixels[y*w:(y+1)*w] + bytes(8) for y in range(h))
        art = IndexedArtwork(w+8, h, room.palette, pixels)
        raw = canonical_json(original)
        with self.assertRaisesRegex(ValueError, "benötigt"):
            prepare_indexed_background(raw, room.name, art.bmp())
        result = prepare_indexed_background(raw, room.name, art.bmp(), True)
        updated = parse_document(result.project).rooms[0]
        self.assertEqual(updated.geometry.room_width, w+8)
        self.assertEqual(updated.hotspots, room.hotspots)
        self.assertEqual(updated.zplanes[0].pixels[:w+8], mask.pixels[:w] + bytes(8))

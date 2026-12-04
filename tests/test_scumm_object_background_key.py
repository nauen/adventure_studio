"""ScummC object trans is a static exact palette-index substitution, not alpha."""

from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import RoomHotspot, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document


class ObjectBackgroundKeyTest(unittest.TestCase):
    def room(self):
        base = scrolling_fixture()
        palette = ((2, 4, 8), (201, 50, 20), (201, 50, 20), (15, 204, 80))
        pixels = bytes(3 if x % 2 else 0 for x in range(len(base.pixels)))
        marker = RoomHotspot("Surface", "Surface", "Surface", 33, 20, 8, 8,
                             sprite_pixels=bytes([2, 1, 2, 1, 1, 2, 1, 2] * 8),
                             open_sprite_pixels=bytes([1] * 64))
        return replace(base, pixels=pixels, palette=palette, hotspots=(marker,), use_rules=(), goal_text="Shown")

    def test_exact_key_preserves_same_rgb_at_other_index_and_renders_authored_origin(self):
        from adventure_studio.scumm_object_background_key import compose_object_indices

        room = self.room()
        hotspot = room.hotspots[0]
        obtained = compose_object_indices(room, hotspot, 1, 2)
        self.assertEqual(obtained, bytes([3, 1, 3, 1, 1, 0, 1, 0] * 8))
        self.assertEqual(compose_object_indices(room, hotspot, 2, 2), hotspot.open_sprite_pixels)
        self.assertEqual(compose_object_indices(room, hotspot, 1, None), hotspot.sprite_pixels)
        self.assertRaises(ValueError, compose_object_indices, room, hotspot, 3, 2)

    def test_opt_in_retains_raw_sprite_and_emits_atomic_native_setting(self):
        from adventure_studio.scumm_object_background_key import author_object_background_key

        room = self.room()
        doc = GameDocument("ObjectKey", (room,))
        original = canonical_json(doc)
        author = author_object_background_key
        self.assertNotIn("object_background_key", original)
        updated = author(original, room.name, "Surface", 2)
        parsed = parse_document(updated)
        changed = replace(room.hotspots[0], object_background_key=2)
        self.assertEqual(parsed, replace(doc, rooms=(replace(room, hotspots=(changed,)),)))
        self.assertIn("        trans = 2;", scummc_room_source(parsed.rooms[0]))
        self.assertNotIn("        trans =", scummc_room_source(room))
        self.assertEqual(author(updated, room.name, "Surface", None), original)

    def test_native_byte_and_no_selection_contract(self):
        from adventure_studio.scumm_object_background_key import author_object_background_key

        room = self.room()
        raw = canonical_json(GameDocument("ObjectKey", (room,)))
        for key in (-1, 256, True, 2.5, "2"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                author_object_background_key(raw, room.name, "Surface", key)
        for key in (0, 255):
            self.assertEqual(parse_document(author_object_background_key(raw, room.name, "Surface", key))
                             .rooms[0].hotspots[0].object_background_key, key)
        with self.assertRaises(ValueError):
            author_object_background_key(raw, room.name, "missing", 2)


    def test_story_recomposition_keeps_the_native_key_without_overwriting_other_data(self):
        from examples.build_lighthouse import EXAMPLE
        from adventure_studio.scumm_object_background_key import author_object_background_key
        from adventure_studio.studio_sequences import compose_story_project

        story = EXAMPLE.read_text()
        raw = compose_story_project(story)
        updated = author_object_background_key(raw, "Harbor", "HarborNote", 2)
        original_doc = parse_document(raw)
        keyed_doc = parse_document(compose_story_project(story, updated))
        harbor = next(r for r in original_doc.rooms if r.name == "Harbor")
        harbor_keyed = replace(harbor, hotspots=tuple(
            replace(h, object_background_key=2) if h.id == "HarborNote" else h for h in harbor.hotspots
        ))
        self.assertEqual(keyed_doc, replace(original_doc, rooms=tuple(
            harbor_keyed if r is harbor else r for r in original_doc.rooms
        )))


if __name__ == "__main__":
    unittest.main()

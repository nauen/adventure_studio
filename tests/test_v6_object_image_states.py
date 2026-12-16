from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import (MAX_OBJECT_IMAGE_STATE, ObjectImageState,
    destination_fixture, scrolling_fixture, write_room_sources)
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document


class ObjectImageStatesTest(unittest.TestCase):
    def setUp(self):
        self.room = scrolling_fixture()
        self.door = next(h for h in self.room.hotspots if h.id == "Door")
        self.base = replace(self.door, third_sprite_pixels=self.door.sprite_pixels)
        self.mask = bytes([1, 0]) * (self.door.width * self.door.height // 2)
        self.extra = ObjectImageState(self.door.open_sprite_pixels, (self.mask,))

    def document(self, door):
        room = replace(self.room, hotspots=tuple(door if h.id == door.id else h for h in self.room.hotspots))
        return GameDocument("image_states", (room, destination_fixture()))

    def test_roundtrip_compiler_assets_and_independent_masks(self):
        door = replace(self.base, extra_image_states=(self.extra,))
        initial = self.document(door)
        restored = parse_document(canonical_json(initial))
        self.assertEqual(restored, initial)
        self.assertEqual(door.image_state(4).masks, (self.mask,))
        self.assertEqual(door.image_state(3).masks, ())
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, source = write_room_sources(restored.rooms[0], folder)
            self.assertIn('{ 0, 0, "DoorThird.bmp" }, { 0, 0, "Door.state04.bmp", { "Door.state04Z01.bmp" } }', source.read_text())
            self.assertEqual((folder / "Door.state04.bmp").read_bytes(),
                             (folder / "DoorOpen.bmp").read_bytes())
            self.assertTrue((folder / "Door.state04Z01.bmp").is_file())
            self.assertTrue((folder / "Door.bmp").is_file())
            self.assertFalse((folder / "DoorThirdZ01.bmp").is_file())

    def test_native_source_bound_and_no_gaps(self):
        count = MAX_OBJECT_IMAGE_STATE - 3
        last = replace(self.base, extra_image_states=(self.extra,) * count)
        self.assertEqual(last.image_state(MAX_OBJECT_IMAGE_STATE), self.extra)
        with TemporaryDirectory() as work:
            _, source = write_room_sources(self.document(last).rooms[0], Path(work))
            self.assertIn('"Door.state09.bmp"', source.read_text())
        for bad, message in (
            (replace(last, extra_image_states=(self.extra,) * (count + 1)), "ScummC supports"),
            (replace(self.door, extra_image_states=(self.extra,)), "without gaps"),
            (replace(self.base, extra_image_states=(replace(self.extra, masks=(b'\x01',)),)), "must match sprite"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                parse_document(canonical_json(self.document(bad)))

    def test_normal_png_import_and_mask_replacement(self):
        from PIL import Image
        from adventure_studio.studio_sequences import (import_object_state_image, import_object_zplane,
            load_object_zplane_draft, remove_object_zplane, scale_object_state_choices)
        raw = canonical_json(self.document(self.base))
        with TemporaryDirectory() as work:
            folder = Path(work)
            png = folder / "image.png"
            mask = folder / "mask.png"
            size = self.door.width, self.door.height
            Image.new("RGB", size, self.room.palette[2]).save(png)
            Image.new("L", size, 255).save(mask)
            with self.assertRaisesRegex(ValueError, "Bildzustand 4"):
                import_object_state_image(raw, self.room.name, "Door", png, 5)
            raw = import_object_state_image(raw, self.room.name, "Door", png, 4)
            self.assertEqual(scale_object_state_choices(raw, self.room.name, "Door"), (0, 1, 2, 3, 4))
            raw = import_object_zplane(raw, self.room.name, "Door", mask, 4, 1)
            raw = import_object_state_image(raw, self.room.name, "Door", png, 4)
            draft = load_object_zplane_draft(raw, self.room.name, "Door", 4, 1)
            self.assertEqual(draft[-1], bytes([1]) * (size[0] * size[1]))
            raw = remove_object_zplane(raw, draft)
            door = next(h for h in parse_document(raw).rooms[0].hotspots if h.id == "Door")
            self.assertEqual(door.image_state(4).masks, ())
            self.assertEqual(door.image_state(1), self.base.image_state(1))

    def test_start_image_uses_existing_states_and_keeps_old_exports_unchanged(self):
        from adventure_studio.studio_object_initial_image import set_object_initial_image

        door = replace(self.base, extra_image_states=(self.extra,))
        raw = canonical_json(self.document(door))
        self.assertNotIn('"initial_image_state"', raw)
        for choice, expected in (("4", 4), ("0", 0), ("auto", None)):
            raw = set_object_initial_image(raw, self.room.name, "Door", choice)
            doc = parse_document(raw)
            actual = next(item for item in doc.rooms[0].hotspots if item.id == "Door")
            self.assertEqual(actual, replace(door, initial_image_state=expected))
            with TemporaryDirectory() as work:
                _, source = write_room_sources(doc.rooms[0], Path(work))
                body = source.read_text().split("    object Door {", 1)[1].split("        verb(", 1)[0]
                self.assertIn(f"        state = {1 if expected is None else expected};", body)
        self.assertEqual(raw, canonical_json(self.document(door)))
        for bad in (-1, 5, True, "4"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "vorhandenes Objektbild"):
                parse_document(canonical_json(self.document(replace(door, initial_image_state=bad))))
        with self.assertRaisesRegex(ValueError, "vorhandenes Startbild"):
            set_object_initial_image(raw, self.room.name, "Door", "5")

    def test_generated_dialog_rewards_keep_their_automatic_hidden_state(self):
        from adventure_studio.studio_object_initial_image import _choices
        from adventure_studio.scumm_assets import initially_hidden_objects

        doc = self.document(self.door)
        room = doc.rooms[0]
        other = next(h for h in room.hotspots if h.id != self.door.id)
        room = replace(room, hotspots=tuple(replace(h, talk_rewards=(self.door.id,))
                                          if h.id == other.id else h for h in room.hotspots))
        self.assertIn(self.door.id, initially_hidden_objects(room))
        self.assertEqual(_choices(room, self.door), ())

    def test_image_walk_points_persist_independently_and_export_signed_offsets(self):
        from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
        door = replace(self.base, extra_image_states=(self.extra,))
        base = canonical_json(self.document(door))
        self.assertNotIn('"image_walk_points"', base)
        raw = set_object_image_walk_point(base, self.room.name, "Door", 1, (door.x - 8, door.y + 20))
        raw = set_object_image_walk_point(raw, self.room.name, "Door", 4, (door.x + 8, door.y + 32))
        stored = parse_document(raw)
        saved_door = next(o for o in stored.rooms[0].hotspots if o.id == "Door")
        self.assertEqual(saved_door.image_walk_points, ((1, -8, 20), (4, 8, 32)))
        self.assertEqual(saved_door.image_state(4).masks, (self.mask,))
        self.assertEqual(saved_door.image_walk_offset(3), (0, 0))
        with TemporaryDirectory() as work:
            _, script = write_room_sources(stored.rooms[0], Path(work))
            body = script.read_text()
            self.assertIn('{ -8, 20, "Door.bmp" }', body)
            self.assertIn('{ 8, 32, "Door.state04.bmp", { "Door.state04Z01.bmp" } }', body)
        raw = set_object_image_walk_point(raw, self.room.name, "Door", 4, None)
        self.assertIn('"image_walk_points"', raw)
        raw = set_object_image_walk_point(raw, self.room.name, "Door", 1, None)
        self.assertEqual(raw, base)
        with self.assertRaisesRegex(ValueError, "vorhandenes Objektbild"):
            set_object_image_walk_point(base, self.room.name, "Door", 5, (20, 20))
        with self.assertRaisesRegex(ValueError, "Raumgrafik"):
            set_object_image_walk_point(base, self.room.name, "Door", 4, (-1, 20))

    def test_image_walk_points_are_retained_when_story_rooms_are_refreshed(self):
        from examples.build_station import EXAMPLE, author_project
        from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import compose_story_project

        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        updated = set_object_image_walk_point(raw, "Service", "StatusPanel", 1, (48, 100))
        doc = parse_document(compose_story_project(story, updated))
        room = next(room for room in doc.rooms if room.name == "Service")
        obj = next(h for h in room.hotspots if h.id == "StatusPanel")
        self.assertEqual(obj.image_walk_points, ((1, -8, 60),))

    def test_existing_interaction_can_set_and_check_image_four(self):
        from adventure_studio.studio_sequences import append_sequence_step
        from adventure_studio.scumm_project import ObjectStateStep
        raw = canonical_json(self.document(replace(self.base, extra_image_states=(self.extra,))))
        raw = append_sequence_step(raw, self.room.name, "Door", "Push",
                                   "Objektzustand setzen", None, None, "Door", 4)
        assert parse_document(raw).interaction_sequences[0].steps == (ObjectStateStep("Door", 4),)
        document = parse_document(raw)
        checked = replace(document.interaction_sequences[0], condition_hotspot_id="Door", condition_state=4)
        self.assertEqual(parse_document(canonical_json(replace(document, interaction_sequences=(checked,))))
                         .interaction_sequences[0].condition_state, 4)

    def test_existing_background_and_composition_previews_use_the_selected_image(self):
        from adventure_studio.scumm_object_background_key import compose_object_indices
        from adventure_studio.studio_sequences import render_scale_object_layers
        door = replace(self.base, extra_image_states=(self.extra,))
        document = self.document(door)
        self.assertEqual(compose_object_indices(document.rooms[0], door, 4, None), self.extra.pixels)
        image, _ = render_scale_object_layers(canonical_json(document), self.room.name, (("Door", 4),), 0)
        self.assertEqual(image.getpixel((door.x // 8 * 8, door.y)), self.room.palette[self.extra.pixels[0]])

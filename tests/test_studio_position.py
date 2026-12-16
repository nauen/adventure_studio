import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from adventure_studio.studio_service import change_position, item_position, report_text
from adventure_studio.story import Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm


SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story_chain.json").read_text(encoding="utf-8")


class StudioPositionTests(unittest.TestCase):
    def test_v1_story_stays_byte_identical_when_not_positioned(self):
        original = parse_story_document(SAMPLE)
        self.assertEqual(original.placements, ())
        self.assertEqual(json.loads(canonical_story_json(original))["format_version"], 1)
        self.assertEqual(compile_story_to_scumm(original), compile_story_to_scumm(parse_story_document(SAMPLE)))

    def test_position_change_creates_v3_roundtrip_and_moves_hotspot(self):
        old_x, old_y = item_position(SAMPLE, "Key")
        result = change_position(SAMPLE, "Key", 270, 130)
        data = json.loads(result.story_json)
        self.assertEqual(data["format_version"], 3)
        story = parse_story_document(result.story_json)
        self.assertEqual(story.placements, (Placement("Key", 270, 130),))
        self.assertEqual(item_position(result.story_json, "Key"), (270, 130))
        self.assertNotEqual((old_x, old_y), (270, 130))
        self.assertIn("hinzugefügt: placement Key", report_text(result.report))
        self.assertEqual(canonical_story_json(story), result.story_json)

    def test_invalid_positions_fail_without_changing_story(self):
        for x, y in ((-1, 50), (20, -1), (20, True), (True, 20)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                change_position(SAMPLE, "Key", x, y)
        with self.assertRaises(ValueError):
            change_position(SAMPLE, "Missing", 50, 50)

    def test_goal_room_decoration_has_narrower_geometry(self):
        from adventure_studio.studio_service import add_decoration

        decorated = add_decoration(SAMPLE, "Archive", "Lamp", "Lamp", "Old lamp")
        authored = change_position(decorated.story_json, "Lamp", 410, 120)
        self.assertIn("FIXTURE_ROOM_GEOMETRY", authored.report.export_warning)
        self.assertEqual(item_position(authored.story_json, "Lamp"), (410, 120))
        with self.assertRaisesRegex(ValueError, "geometry"):
            compile_story_to_scumm(parse_story_document(authored.story_json))
        self.assertEqual(item_position(change_position(decorated.story_json, "Lamp", 100, 120).story_json, "Lamp"),
                         (100, 120))

    def test_fixture_boundaries_do_not_limit_story_coordinates(self):
        for x, y in ((630, 100), (20, 190), (1000, 300)):
            with self.subTest(x=x, y=y):
                edited = change_position(SAMPLE, "Key", x, y)
                self.assertEqual(item_position(edited.story_json, "Key"), (x, y))
                self.assertIn("FIXTURE_ROOM_GEOMETRY", edited.report.export_warning)
                with self.assertRaisesRegex(ValueError, "geometry"):
                    compile_story_to_scumm(parse_story_document(edited.story_json))

    def test_native_hotspot_click_uses_actual_dimensions_and_preserves_resources(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            native_hotspot_geometry, native_hotspot_click_position, author_hotspot_position)

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("position_native", (room, destination_fixture())))
        self.assertEqual(native_hotspot_geometry(raw, "Harbor", "Door"), (450, 100, 16, 16))
        self.assertEqual(native_hotspot_click_position(raw, "Harbor", "Door", (620, 180)), (620, 180))
        for point in ((625, 180), (620, 185), (-1, 0), (True, 20), (20.5, 50)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                native_hotspot_click_position(raw, "Harbor", "Door", point)
        moved = author_hotspot_position(raw, "Harbor", "Key", 360, 120)
        before = parse_document(raw)
        self.assertEqual(parse_document(moved), replace(before, rooms=(
            replace(room, hotspots=tuple(
                replace(h, x=360, y=120, authored_hotspot_position=True) if h.id == "Key" else h
                for h in room.hotspots)), before.rooms[1])))
        door = author_hotspot_position(raw, "Harbor", "Door", 480, 80)
        updated = parse_document(door).rooms[0]
        self.assertEqual(updated, replace(room, hotspots=tuple(
            replace(h, x=480, y=80, authored_exit_position=True) if h.id == "Door" else h
            for h in room.hotspots)))
        self.assertIsNone(native_hotspot_geometry(raw, "Cellar", "Door"))
        with self.assertRaises(ValueError):
            author_hotspot_position(raw, "Cellar", "Door", 80, 80)

    def test_linked_position_uses_story_proposal_and_keeps_native_exit(self):
        from adventure_studio.studio_sequences import (
            author_exit_position, author_hotspot_position, compose_story_project)
        from adventure_studio.studio_service import accept_proposal
        from adventure_studio.studio_gradio import prepare_native_story_position
        from adventure_studio.scumm_project import parse_document

        raw = compose_story_project(SAMPLE)
        native = author_exit_position(raw, "Harbor", "Door", 480, 80, arrival_position=(180, 112))
        native = author_hotspot_position(native, "Harbor", "Key", 340, 122)
        proposal = prepare_native_story_position(SAMPLE, native, "Harbor", "Key", 270, 130)
        story = accept_proposal(SAMPLE, proposal)
        self.assertEqual(item_position(story, "Key"), (270, 130))
        composed = parse_document(compose_story_project(story, native))
        previous = parse_document(native)
        key = next(h for h in composed.rooms[0].hotspots if h.id == "Key")
        self.assertEqual((key.x, key.y), (270, 130))
        self.assertEqual(next(h for h in composed.rooms[0].hotspots if h.id == "Door"),
                         next(h for h in previous.rooms[0].hotspots if h.id == "Door"))
        with self.assertRaises(ValueError):
            prepare_native_story_position(SAMPLE, native, "Harbor", "Door", 270, 130)
        with self.assertRaises(ValueError):
            prepare_native_story_position(SAMPLE, native, "Cellar", "Key", 270, 130)

    def test_arrival_click_uses_destination_geometry_and_preserves_source_exit(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            exit_arrival_info, exit_arrival_click_position, author_exit_position)

        harbor, cellar = scrolling_fixture(), destination_fixture()
        raw = canonical_json(GameDocument("arrival_visual", (harbor, cellar)))
        self.assertEqual(exit_arrival_info(raw, "Harbor", "Door"),
                         ("Cellar", None, (cellar.ego_start_x, cellar.ego_start_y)))
        self.assertIsNone(exit_arrival_info(raw, "Harbor", "Key"))
        self.assertEqual(exit_arrival_click_position(raw, "Harbor", "Door", (319, 199)), (319, 199))
        self.assertEqual(exit_arrival_click_position(raw, "Cellar", "Stairs", (600, 100)), (600, 100))
        for point in ((320, 100), (100, 200), (-1, 0), (True, 20), (20.5, 50)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                exit_arrival_click_position(raw, "Harbor", "Door", point)
        with self.assertRaises(ValueError):
            exit_arrival_click_position(raw, "Harbor", "Key", (100, 100))
        point = exit_arrival_click_position(raw, "Harbor", "Door", (104, 100))
        changed = author_exit_position(raw, "Harbor", "Door", 450, 100, arrival_position=point)
        before = parse_document(raw)
        self.assertEqual(parse_document(changed), replace(before, rooms=(
            replace(harbor, hotspots=tuple(
                replace(h, authored_exit_position=True, arrival_position=point) if h.id == "Door" else h
                for h in harbor.hotspots)), cellar)))
        self.assertEqual(exit_arrival_info(changed, "Harbor", "Door"),
                         ("Cellar", (104, 100), (cellar.ego_start_x, cellar.ego_start_y)))
        reset = author_exit_position(changed, "Harbor", "Door", 450, 100, arrival_position=None)
        self.assertIsNone(exit_arrival_info(reset, "Harbor", "Door")[1])

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_arrival_preview_distinguishes_saved_default_and_draft(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, author_exit_position, render_exit_arrival_preview)

        raw = compose_story_project(SAMPLE)
        baseline = render_exit_arrival_preview(raw, "Harbor", "Door")
        self.assertEqual(baseline.size, (640, 200))
        saved = author_exit_position(raw, "Harbor", "Door", 450, 100, arrival_position=(180, 112))
        preview = render_exit_arrival_preview(saved, "Harbor", "Door", (200, 125))
        self.assertEqual(preview.getpixel((180, 112)), (255, 190, 60))
        self.assertEqual(preview.getpixel((200, 125)), (255, 255, 255))
        self.assertIsNone(render_exit_arrival_preview(raw, "Harbor", "Key"))

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_actor_composition_selects_authored_animation_frames_not_commands(self):
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.scumm_costume import CostumeAsset, CostumeAnimation, CostumeDirection, CostumeFrame
        from adventure_studio.studio_actors import (
            add_actor, actor_pose_animation_choices, actor_pose_directions, actor_pose_frame_choices,
            render_scaled_actor_pose)
        from adventure_studio.studio_sequences import (
            author_room_walkbox, author_room_scale_curve, edit_scale_actor_poses,
            render_scale_actor_poses, render_room_scale_preview)

        palette = tuple([(0, 0, 0)] * 16 + [(0, 0, 0), (230, 20, 40), (20, 230, 40)] + [(0, 0, 0)] * 29)
        idle = CostumeFrame("Idle", 8, 8, bytes([1]) * 64, -4, -7)
        gesture = CostumeFrame("Gesture", 8, 8, bytes([2]) * 64, -2, -5)
        costume = CostumeAsset("PoseCoat", palette, (idle, gesture), (
            CostumeAnimation("stand", (CostumeDirection("W", ("Idle",)),), 12),
            CostumeAnimation("gesture", (CostumeDirection("E", ("COUNT", "Idle", "Gesture", "Idle", "HIDE")),
                                         CostumeDirection("N", ("NOP",))), 24),
            CostumeAnimation("commands", (CostumeDirection("S", ("SHOW", "NOP")),), 28)))
        raw = canonical_json(GameDocument("pose_frames", (scrolling_fixture(), destination_fixture()),
                                          costumes=(costume,)))
        raw = add_actor(raw, "PreviewActor", "PoseCoat", "Harbor", 160, 110, "W", "")
        raw = author_room_walkbox(raw, "Harbor", 1, "24,80; 616,80; 616,145; 24,145")
        self.assertEqual(actor_pose_animation_choices(raw, "PreviewActor"), ("stand", "gesture"))
        self.assertEqual(actor_pose_directions(raw, "PreviewActor", "gesture"), ("E",))
        self.assertEqual(actor_pose_frame_choices(raw, "PreviewActor", "gesture", "E"), ("Idle", "Gesture"))
        image, offset, frame = render_scaled_actor_pose(raw, "PreviewActor", "E", 255,
                                                        animation="gesture", frame_id="Gesture")
        self.assertEqual((image.getpixel((0, 0)), offset, frame), ((20, 230, 40, 255), (-2, -5), "Gesture"))
        for animation, direction, frame_id in (("gesture", "E", "COUNT"), ("gesture", "N", "Idle"),
                                                ("stand", "W", "Gesture"), ("missing", "E", None)):
            with self.assertRaises(ValueError):
                render_scaled_actor_pose(raw, "PreviewActor", direction, 255,
                                         animation=animation, frame_id=frame_id)
        fields = (1, 255, 70, 255, 150, "1")
        candidate = author_room_scale_curve(raw, "Harbor", *fields)
        poses = edit_scale_actor_poses(candidate, "Harbor", (), "set", "PreviewActor", (160, 110), "E", -1,
                                       animation="gesture", frame_id="Gesture")
        self.assertEqual(poses, (("PreviewActor", 160, 110, "E", -1, "gesture", "Gesture"),))
        image, samples = render_scale_actor_poses(candidate, "Harbor", poses)
        self.assertEqual(image.getpixel((158, 105)), (20, 230, 40))
        self.assertEqual(samples[0][-1], "Gesture")
        image, _ = render_room_scale_preview(raw, "Harbor", *fields, point=(160, 110),
            actor_id="PreviewActor", direction="E", animation="gesture", frame_id="Gesture")
        self.assertEqual(image.getpixel((158, 105)), (20, 230, 40))
        self.assertEqual(parse_document(raw).actors[0].direction, "W")
        self.assertEqual(parse_document(raw).costumes[0], costume)

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_scal_costume_preview_uses_direction_palette_transparency_and_origin(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.scumm_costume import CostumeAsset, CostumeAnimation, CostumeDirection, CostumeFrame
        from adventure_studio.studio_actors import add_actor, render_scaled_actor_pose
        from adventure_studio.studio_sequences import author_room_walkbox, render_room_scale_preview

        palette = tuple([(0, 0, 0)] * 16 + [(0, 0, 0), (230, 20, 40), (20, 230, 40)] + [(0, 0, 0)] * 29)
        west = CostumeFrame("West", 8, 8, bytes([1, 0, 0, 0, 0, 0, 0, 1] * 8), -4, -7)
        east = CostumeFrame("East", 8, 8, bytes([2, 0, 0, 0, 0, 0, 0, 2] * 8), -4, -7)
        costume = CostumeAsset("PreviewCoat", palette, (west, east),
                               (CostumeAnimation("stand", (CostumeDirection("W", ("West",)),
                                                          CostumeDirection("E", ("East",))), 12),))
        raw = canonical_json(GameDocument("scal_costume", (scrolling_fixture(), destination_fixture()),
                                          costumes=(costume,)))
        raw = add_actor(raw, "PreviewActor", "PreviewCoat", "Harbor", 160, 110, "W", "")
        raw = author_room_walkbox(raw, "Harbor", 1, "24,80; 616,80; 616,145; 24,145")
        pose, offset, frame = render_scaled_actor_pose(raw, "PreviewActor", "W", 255)
        self.assertEqual((pose.size, offset, frame), ((8, 8), (-4, -7), "West"))
        self.assertEqual(pose.getpixel((0, 0)), (230, 20, 40, 255))
        self.assertEqual(pose.getpixel((1, 0)), (0, 0, 0, 0))
        pose, offset, frame = render_scaled_actor_pose(raw, "PreviewActor", "E", 127)
        self.assertEqual((pose.size, offset, frame), ((4, 4), (-2, -3), "East"))
        for direction in ("N", "invalid"):
            with self.assertRaises(ValueError):
                render_scaled_actor_pose(raw, "PreviewActor", direction, 255)
        fields = (1, 255, 70, 255, 150, "1")
        background, _ = render_room_scale_preview(raw, "Harbor", *fields)
        image, sample = render_room_scale_preview(raw, "Harbor", *fields, point=(160, 110),
                                                   actor_id="PreviewActor", direction="E")
        self.assertEqual(sample, (1, 160, 110, 255, 8))
        self.assertEqual(image.getpixel((156, 103)), (20, 230, 40))
        self.assertEqual(image.getpixel((157, 103)), background.getpixel((157, 103)))
        self.assertEqual(parse_document(raw).actors[0].direction, "W")
        self.assertEqual(parse_document(raw).rooms[0].scale_curves, ())

        from adventure_studio.studio_sequences import (
            new_room_zplane_draft, paint_room_zplane_draft, commit_room_zplane_draft,
            author_room_walkbox_zplane, scale_preview_mask_index)
        draft = new_room_zplane_draft(raw, "Harbor", 1)
        draft = paint_room_zplane_draft(raw, draft, (156, 106), 1, True)
        masked = commit_room_zplane_draft(raw, draft)
        draft = new_room_zplane_draft(masked, "Harbor", 2)
        draft = paint_room_zplane_draft(masked, draft, (163, 106), 1, True)
        masked = commit_room_zplane_draft(masked, draft)
        masked = author_room_walkbox_zplane(masked, "Harbor", 1, 1)
        self.assertEqual(scale_preview_mask_index(masked, "Harbor", 1, 0), 1)
        self.assertEqual(scale_preview_mask_index(masked, "Harbor", 1, 2), 2)
        self.assertEqual(scale_preview_mask_index(masked, "Harbor", 1, -1), 0)
        for plane in (3, True, 1.5, -2):
            with self.assertRaises(ValueError):
                scale_preview_mask_index(masked, "Harbor", 1, plane)
        base, _ = render_room_scale_preview(masked, "Harbor", *fields)
        for plane, left, right in ((0, base.getpixel((156, 106)), (20, 230, 40)),
                                    (2, (20, 230, 40), base.getpixel((163, 106))),
                                    (-1, (20, 230, 40), (20, 230, 40))):
            clipped, sample = render_room_scale_preview(masked, "Harbor", *fields,
                point=(160, 110), actor_id="PreviewActor", direction="E", zclip=plane)
            self.assertEqual(sample, (1, 160, 110, 255, 8))
            self.assertEqual(clipped.getpixel((156, 106)), left)
            self.assertEqual(clipped.getpixel((163, 106)), right)
        self.assertEqual(parse_document(masked).rooms[0].walkboxes[0].mask, 1)
        self.assertEqual(parse_document(masked).actors, parse_document(raw).actors)

        # Opaque object states replace their own plane rectangle, not OR
        # with the background. A missing plane and a hidden image leave it alone.
        from adventure_studio.scumm_assets import RoomHotspot
        from adventure_studio.studio_sequences import render_scale_object_layer
        project = parse_document(masked)
        room = project.rooms[0]
        curtain = RoomHotspot("Curtain", "curtain", "A curtain.", 152, 96, 16, 16,
            sprite_pixels=bytes([1]) * 256, open_sprite_pixels=bytes([2]) * 256,
            third_sprite_pixels=bytes([3]) * 256,
            object_zplane_pixels=bytes([1]) * 256, open_object_zplane_pixels=bytes(256))
        with_object = canonical_json(replace(project, rooms=(
            replace(room, hotspots=(*room.hotspots, curtain)), *project.rooms[1:])))
        for state, sprite, bit in ((0, room.palette[room.pixels[106 * 640 + 156]], 255),
                                   (1, room.palette[1], 255),
                                   (2, room.palette[2], 0),
                                   (3, room.palette[3], 255)):
            art, mask = render_scale_object_layer(with_object, "Harbor", "Curtain", state, 1)
            self.assertEqual(art.getpixel((156, 106)), sprite)
            self.assertEqual(mask.getpixel((156, 106)), bit)
            self.assertEqual(mask.getpixel((163, 106)), 255 if state == 1 else 0)
            image, sample = render_room_scale_preview(with_object, "Harbor", *fields,
                point=(160, 110), actor_id="PreviewActor", direction="E",
                object_id="Curtain", object_state=state)
            self.assertEqual(sample, (1, 160, 110, 255, 8))
            if state == 2:
                self.assertEqual(image.getpixel((156, 106)), (20, 230, 40))
            else:
                background, _ = render_room_scale_preview(with_object, "Harbor", *fields,
                    object_id="Curtain", object_state=state)
                self.assertEqual(image.getpixel((156, 106)), background.getpixel((156, 106)))
        # A mask in a different plane is unaffected.
        _, mask = render_scale_object_layer(with_object, "Harbor", "Curtain", 1, 2)
        self.assertEqual(mask.getpixel((156, 106)), 0)
        self.assertEqual(mask.getpixel((163, 106)), 255)
        for obj, state in (("Curtain", 4), ("Door", 3), ("Missing", 1), ("Curtain", True)):
            with self.assertRaises(ValueError):
                render_scale_object_layer(with_object, "Harbor", obj, state, 1)
        self.assertEqual(parse_document(with_object).rooms[0].hotspots[-1], curtain)

        from adventure_studio.studio_sequences import render_scale_object_layers, edit_scale_object_layers
        screen = RoomHotspot("Screen", "screen", "A screen.", 160, 96, 16, 16,
            sprite_pixels=bytes([4]) * 256, object_zplane_pixels=bytes(256))
        project = parse_document(with_object)
        layered = canonical_json(replace(project, rooms=(
            replace(project.rooms[0], hotspots=(*project.rooms[0].hotspots, screen)), *project.rooms[1:])))
        layers = edit_scale_object_layers(layered, "Harbor", (), "set", "Curtain", 1)
        layers = edit_scale_object_layers(layered, "Harbor", layers, "set", "Screen", 1)
        self.assertEqual(layers, (("Curtain", 1), ("Screen", 1)))
        art, mask = render_scale_object_layers(layered, "Harbor", layers, 1)
        self.assertEqual((art.getpixel((156, 106)), mask.getpixel((156, 106))), (room.palette[1], 255))
        self.assertEqual((art.getpixel((163, 106)), mask.getpixel((163, 106))), (room.palette[4], 0))
        image, sample = render_room_scale_preview(layered, "Harbor", *fields,
            point=(160, 110), actor_id="PreviewActor", direction="E", object_layers=layers)
        self.assertEqual(sample, (1, 160, 110, 255, 8))
        self.assertEqual(image.getpixel((163, 106)), (20, 230, 40))
        reverse = edit_scale_object_layers(layered, "Harbor", layers, "earlier", "Screen", 1)
        art, mask = render_scale_object_layers(layered, "Harbor", reverse, 1)
        self.assertEqual((art.getpixel((163, 106)), mask.getpixel((163, 106))), (room.palette[1], 255))
        self.assertEqual(edit_scale_object_layers(layered, "Harbor", reverse, "later", "Screen", 1), layers)
        hidden = edit_scale_object_layers(layered, "Harbor", layers, "set", "Screen", 0)
        self.assertEqual(hidden, (("Curtain", 1), ("Screen", 0)))
        self.assertEqual(render_scale_object_layers(layered, "Harbor", hidden, 1)[1].getpixel((163, 106)), 255)
        self.assertEqual(edit_scale_object_layers(layered, "Harbor", hidden, "remove", "Screen", 0), (("Curtain", 1),))
        for bad in ((("Curtain", 1), ("Curtain", 2)), (("Screen", 2),), (("Missing", 1),), (("Curtain", True),)):
            with self.assertRaises(ValueError):
                render_scale_object_layers(layered, "Harbor", bad, 1)
        with self.assertRaises(ValueError):
            edit_scale_object_layers(layered, "Harbor", layers, "earlier", "Curtain", 1)
        self.assertEqual(parse_document(layered).rooms[0].hotspots[-1], screen)

        from adventure_studio.studio_sequences import edit_scale_actor_poses, render_scale_actor_poses, author_room_scale_curve
        two = add_actor(layered, "SecondActor", "PreviewCoat", "Harbor", 160, 111, "E", "")
        candidate = author_room_scale_curve(two, "Harbor", *fields)
        poses = edit_scale_actor_poses(candidate, "Harbor", (), "set", "SecondActor", (160, 111), "E", -1)
        poses = edit_scale_actor_poses(candidate, "Harbor", poses, "set", "PreviewActor", (160, 110), "W", -1)
        image, samples = render_scale_actor_poses(candidate, "Harbor", poses, layers)
        self.assertEqual(tuple(s[0] for s in samples), ("PreviewActor", "SecondActor"))
        self.assertEqual(image.getpixel((156, 104)), (20, 230, 40))
        # Each actor uses its own world Y in a nonconstant curve.
        perspective = author_room_scale_curve(two, "Harbor", 1, 80, 70, 255, 150, "1")
        _, perspective_samples = render_scale_actor_poses(perspective, "Harbor",
            (("PreviewActor", 160, 110, "W", -1), ("SecondActor", 180, 140, "E", -1)))
        self.assertEqual(tuple((s[0], s[5], s[6]) for s in perspective_samples),
                         (("PreviewActor", 167, 5), ("SecondActor", 233, 7)))
        tied = (("SecondActor", 160, 110, "E", -1), ("PreviewActor", 160, 110, "W", -1))
        tied_image, tied_samples = render_scale_actor_poses(candidate, "Harbor", tied, layers)
        self.assertEqual(tuple(s[0] for s in tied_samples), ("SecondActor", "PreviewActor"))
        self.assertEqual(tied_image.getpixel((156, 104)), (230, 20, 40))
        # The lower actor is masked by ZP01 at the left edge, but the
        # higher actor remains visible; masks do not erase earlier actors.
        clipped = edit_scale_actor_poses(candidate, "Harbor", poses, "set", "SecondActor", (160, 111), "E", 0)
        image, _ = render_scale_actor_poses(candidate, "Harbor", clipped, layers)
        self.assertEqual(image.getpixel((156, 106)), (230, 20, 40))
        image, _ = render_scale_actor_poses(candidate, "Harbor", clipped, layers, background=None)
        self.assertEqual(image.getpixel((163, 106)), (20, 230, 40))
        moved = edit_scale_actor_poses(candidate, "Harbor", clipped, "set", "SecondActor", (180, 130), "E", 2)
        self.assertEqual(len(moved), 2)
        self.assertEqual(edit_scale_actor_poses(candidate, "Harbor", moved, "remove", "SecondActor", None, None, None),
                         (("PreviewActor", 160, 110, "W", -1),))
        for point, direction, plane in (((10, 10), "W", 0), ((160, 110), "N", 0),
                                         ((160, 110), "W", 3)):
            with self.assertRaises(ValueError):
                edit_scale_actor_poses(candidate, "Harbor", poses, "set", "PreviewActor", point, direction, plane)
        with self.assertRaises(ValueError):
            render_scale_actor_poses(candidate, "Harbor", (*poses, poses[0]), layers)
        image, _ = render_room_scale_preview(two, "Harbor", *fields, object_layers=layers, actor_poses=poses)
        self.assertEqual(image.getpixel((156, 104)), (20, 230, 40))
        self.assertEqual(parse_document(two).actors[0].direction, "W")
        self.assertEqual(parse_document(two).actors[-1].y, 111)

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_scale_curve_uses_native_interpolation_and_assigned_boxes(self):
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            author_room_walkbox, author_room_box_connections, author_room_scale_curve,
            scale_curve_click, render_room_scale_preview, room_scale_form_values)

        raw = canonical_json(GameDocument("visual_scal", (scrolling_fixture(), destination_fixture())))
        raw = author_room_walkbox(raw, "Harbor", 1, "24,80; 320,80; 320,145; 24,145")
        raw = author_room_walkbox(raw, "Harbor", 2, "320,80; 616,80; 616,145; 320,145")
        raw = author_room_box_connections(raw, "Harbor", "1-2")
        fields = (1, 80, 70, 255, 150, "1")
        self.assertEqual(scale_curve_click(raw, "Harbor", (200, 150), "lower", 70, 155), (70, 150))
        with self.assertRaises(ValueError):
            scale_curve_click(raw, "Harbor", (200, 69), "lower", 70, 155)
        with self.assertRaises(ValueError):
            scale_curve_click(raw, "Harbor", (640, 100), "upper", 70, 155)
        image, sample = render_room_scale_preview(raw, "Harbor", *fields, point=(160, 110))
        self.assertEqual(image.size, (640, 200))
        self.assertEqual(image.getpixel((0, 70)), (80, 225, 255))
        self.assertEqual(image.getpixel((0, 150)), (255, 190, 60))
        self.assertEqual(sample, (1, 160, 110, 167, 31))
        clean, clean_sample = render_room_scale_preview(raw, "Harbor", *fields, point=(160, 110),
                                                        show_geometry=False)
        self.assertEqual(clean_sample, sample)
        room = parse_document(raw).rooms[0]
        for x, y in ((0, 70), (0, 150), (80, 100)):
            self.assertEqual(clean.getpixel((x, y)), room.palette[room.pixels[y * 640 + x]])
        self.assertNotEqual(clean.getpixel((80, 100)), image.getpixel((80, 100)))
        # The same clean mode must preserve opaque object palette values.
        clean_object, _ = render_room_scale_preview(raw, "Harbor", *fields,
            object_layers=(("Door", 1),), show_geometry=False)
        door = next(h for h in room.hotspots if h.id == "Door")
        self.assertEqual(clean_object.getpixel((door.x // 8 * 8 + 4, door.y + 2)),
                         room.palette[door.sprite_pixels[2 * door.width + 4]])
        _, sample = render_room_scale_preview(raw, "Harbor", *fields, point=(160, 140))
        self.assertEqual(sample, (1, 160, 140, 233, 44))
        for point in ((400, 110), (160, 60), (320, 110)):
            _, sample = render_room_scale_preview(raw, "Harbor", *fields, point=point)
            self.assertIsNone(sample)
        before = parse_document(raw)
        self.assertEqual(room_scale_form_values(raw, "Harbor", 1), (80, 70, 255, 155, "1,2"))
        updated = author_room_scale_curve(raw, "Harbor", *fields)
        after = parse_document(updated)
        self.assertEqual(after.rooms[0].box_routes, before.rooms[0].box_routes)
        self.assertEqual(after.rooms[0].walkboxes[1], before.rooms[0].walkboxes[1])
        self.assertEqual(after.rooms[1:], before.rooms[1:])
        both = author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 150, "1,2")
        _, selected = render_room_scale_preview(both, "Harbor", *fields, point=(160, 110))
        _, removed = render_room_scale_preview(both, "Harbor", *fields, point=(400, 110))
        self.assertEqual(selected, (1, 160, 110, 167, 31))
        self.assertIsNone(removed)
        self.assertEqual(parse_document(both).rooms[0].walkboxes[1].scale_slot, 1)

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_box_links_select_unique_polygons_and_preserve_native_routes(self):
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_sequences import (
            author_room_walkbox, author_room_box_connections, room_box_connections_form_values,
            walkbox_link_click_index, edit_room_box_links, render_room_box_links_preview)

        raw = canonical_json(GameDocument("visual_box_links", (scrolling_fixture(), destination_fixture())))
        for index, corners in enumerate(("24,80; 200,80; 200,145; 24,145",
                                         "200,80; 400,80; 400,145; 200,145",
                                         "400,80; 616,80; 616,145; 400,145"), 1):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        self.assertEqual(walkbox_link_click_index(raw, "Harbor", (100, 100)), 1)
        self.assertEqual(walkbox_link_click_index(raw, "Harbor", (300, 100)), 2)
        for point in ((200, 100), (10, 10), (640, 100), (True, 100), (100.5, 100)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                walkbox_link_click_index(raw, "Harbor", point)
        draft = edit_room_box_links(raw, "Harbor", "", 2, 1, True)
        draft = edit_room_box_links(raw, "Harbor", draft, 2, 3, True)
        self.assertEqual(draft, "1-2; 2-3")
        self.assertEqual(edit_room_box_links(raw, "Harbor", draft, 1, 2, True), draft)
        self.assertEqual(edit_room_box_links(raw, "Harbor", draft, 2, 1, False), "2-3")
        with self.assertRaises(ValueError):
            edit_room_box_links(raw, "Harbor", draft, 1, 3, True)
        with self.assertRaises(ValueError):
            edit_room_box_links(raw, "Harbor", draft, 1, 1, True)
        preview = render_room_box_links_preview(raw, "Harbor", draft, 1, 2)
        self.assertEqual(preview.size, (640, 200))
        self.assertEqual(preview.getpixel((200, 112)), (255, 255, 255))
        self.assertEqual(room_box_connections_form_values(raw, "Harbor")[0], "")
        updated = author_room_box_connections(raw, "Harbor", draft)
        matrix = parse_document(updated).rooms[0].box_routes
        self.assertEqual(matrix, ((0, None, None, None), (None, 1, 2, 2),
                                  (None, 1, 2, 3), (None, 2, 2, 3)))
        self.assertEqual(parse_document(updated).rooms[1:], parse_document(raw).rooms[1:])

    def test_structured_camera_cue_edits_are_ordered_and_leave_project_unchanged(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, room_camera_cue_steps, edit_room_camera_cues,
            room_camera_form_values, author_room_camera_plan)
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.scumm_assets import CAMERA_HOLD_MAX_TICKS, CameraCue

        raw = compose_story_project(SAMPLE)
        draft = "follow_ego"
        draft = edit_room_camera_cues(raw, "Harbor", draft, "append", None, "set", 160)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "up", 1)
        self.assertEqual(draft, "set:160;follow_ego")
        draft = edit_room_camera_cues(raw, "Harbor", draft, "append", None, "pan", 460)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "append", None, "wait", None)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "append", None, "hold", 120)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "replace", 4, "hold", 60)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "down", 1)
        draft = edit_room_camera_cues(raw, "Harbor", draft, "remove", 2)
        self.assertEqual(draft, "set:160;pan:460;wait;hold:60")
        self.assertEqual(room_camera_cue_steps(raw, "Harbor", draft),
                         (CameraCue("set", 160), CameraCue("pan", 460),
                          CameraCue("wait"), CameraCue("hold", ticks=60)))
        for hold in (601, CAMERA_HOLD_MAX_TICKS):
            with self.subTest(valid_hold=hold):
                extended = edit_room_camera_cues(raw, "Harbor", draft, "append", None, "hold", hold)
                self.assertEqual(room_camera_cue_steps(raw, "Harbor", extended)[-1],
                                 CameraCue("hold", ticks=hold))
        for action, index, kind, value in (
            ("append", None, "pan", 640), ("append", None, "hold", 0),
            ("append", None, "hold", CAMERA_HOLD_MAX_TICKS + 1), ("append", None, "set", True),
            ("replace", 0, "pan", 20.5), ("up", 0, None, None),
            ("down", 3, None, None), ("remove", 4, None, None)):
            with self.subTest(action=action, index=index, kind=kind), self.assertRaises(ValueError):
                edit_room_camera_cues(raw, "Harbor", draft, action, index, kind, value)
        with self.assertRaises(ValueError):
            room_camera_cue_steps(raw, "Harbor", "set:160;;wait")
        x, y, original_cues, stationary = room_camera_form_values(raw, "Harbor")
        changed = author_room_camera_plan(raw, "Harbor", x, y, draft, stationary)
        self.assertEqual(room_camera_form_values(raw, "Harbor")[2], original_cues)
        self.assertEqual(room_camera_form_values(changed, "Harbor")[2], draft)
        self.assertEqual(parse_document(changed).rooms[1:], parse_document(raw).rooms[1:])
        self.assertEqual(edit_room_camera_cues(raw, "Harbor", "wait", "remove", 0), "")

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_camera_pan_preserves_world_x_and_clamps_viewport(self):
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document, PanCameraStep
        from adventure_studio.studio_sequences import (
            camera_pan_click_x, camera_pan_viewport, render_camera_pan_preview,
            validate_action_movement_draft, append_sequence_step, action_movement_room)

        raw = canonical_json(GameDocument("camera_pan_visual", (scrolling_fixture(), destination_fixture())))
        kind = "Kamera schwenken"
        self.assertEqual(action_movement_room("Harbor", kind, None), "Harbor")
        for requested, left in ((0, 0), (159, 0), (320, 160), (480, 320), (639, 320)):
            self.assertEqual(camera_pan_click_x(raw, "Harbor", (requested, 100)), requested)
            self.assertEqual(camera_pan_viewport(raw, "Harbor", requested), (left, 0, left + 320, 200))
        self.assertEqual(camera_pan_viewport(raw, "Cellar", 280), (0, 0, 320, 200))
        for point in ((640, 100), (100, 200), (-1, 0), (True, 20), (20.5, 50), (20,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                camera_pan_click_x(raw, "Harbor", point)
        image = render_camera_pan_preview(raw, "Harbor", 460)
        self.assertEqual(image.size, (640, 200))
        self.assertEqual(image.getpixel((300, 30)), (80, 225, 255))
        self.assertEqual(image.getpixel((460, 30)), (255, 255, 255))
        validate_action_movement_draft("Harbor", kind, 460, None, ("Harbor", 460))
        with self.assertRaises(ValueError):
            validate_action_movement_draft("Cellar", kind, 460, 100, ("Harbor", 460))
        updated = append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                       None, None, None, None, 460, None)
        self.assertEqual(parse_document(updated).interaction_sequences[0].steps, (PanCameraStep(460),))
        self.assertEqual(parse_document(updated).rooms, parse_document(raw).rooms)

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_object_movement_snaps_and_checks_entire_image(self):
        from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document, MoveObjectStep
        from adventure_studio.studio_sequences import (
            object_movement_click_position, render_object_movement_preview,
            validate_action_movement_draft, append_sequence_step, action_movement_room)

        raw = canonical_json(GameDocument("object_movement_visual", (scrolling_fixture(), destination_fixture())))
        kind = "Objekt versetzen"
        self.assertEqual(action_movement_room("Harbor", kind, "Door"), "Harbor")
        self.assertEqual(object_movement_click_position(raw, "Harbor", "Door", (419, 115)), (416, 112))
        self.assertEqual(object_movement_click_position(raw, "Harbor", "Door", (631, 191)), (624, 184))
        for point in ((632, 184), (624, 192), (-1, 0), (True, 20), (20.5, 50), (20,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                object_movement_click_position(raw, "Harbor", "Door", point)
        for target in ("Key", "Missing"):
            with self.assertRaises(ValueError):
                object_movement_click_position(raw, "Harbor", target, (416, 112))
            self.assertIsNone(render_object_movement_preview(raw, "Harbor", target))
        image = render_object_movement_preview(raw, "Harbor", "Door", (416, 112))
        self.assertEqual(image.size, (640, 200))
        self.assertEqual(image.getpixel((450, 100)), (255, 190, 60))
        self.assertEqual(image.getpixel((416, 112)), (255, 255, 255))
        self.assertEqual(image.getpixel((420, 116)), (95, 60, 35))
        validate_action_movement_draft("Harbor", kind, 416, 112, ("Harbor", 416, 112, "Door"), target="Door")
        with self.assertRaises(ValueError):
            validate_action_movement_draft("Harbor", kind, 416, 112, ("Harbor", 416, 112, "Door"), target="Other")
        updated = append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                       None, None, "Door", None, 416, 112)
        self.assertEqual(parse_document(updated).interaction_sequences[0].steps, (MoveObjectStep("Door", 416, 112),))
        self.assertEqual(parse_document(updated).rooms, parse_document(raw).rooms)

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_transfer_uses_destination_geometry_and_planes(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, action_movement_room, action_movement_click_position,
            render_action_movement_preview, validate_action_movement_draft,
            transfer_plane_choices, new_room_zplane_draft, paint_room_zplane_draft,
            commit_room_zplane_draft)
        from adventure_studio.scumm_project import parse_document

        story = (Path(__file__).resolve().parents[1] / "examples/lighthouse_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        draft = new_room_zplane_draft(raw, "MachineRoom", 1)
        draft = paint_room_zplane_draft(raw, draft, (200, 120), 16, True)
        raw = commit_room_zplane_draft(raw, draft)
        kind = "Actor-Raumtransfer mit Z-Clipping"
        self.assertEqual(action_movement_room("Harbor", kind, "MachineRoom"), "MachineRoom")
        self.assertIsNone(action_movement_room("Harbor", kind, "Harbor"))
        self.assertEqual(action_movement_room("Harbor", "Actor laufen lassen", "MachineRoom"), "Harbor")
        choices = transfer_plane_choices(raw, "Harbor", "MachineRoom", "SpeakerHarborMaster")
        self.assertEqual(tuple(value for _, value in choices), (0, 1))
        self.assertEqual(transfer_plane_choices(raw, "Harbor", "Harbor", "SpeakerHarborMaster"), ())
        self.assertEqual(transfer_plane_choices(raw, "Missing", "MachineRoom", "SpeakerHarborMaster"), ())
        # The editable room model retains nine planes, but native Actor
        # transfers only accept force-clip planes 1 through 4.
        expanded = raw
        for plane in range(2, 10):
            expanded = commit_room_zplane_draft(expanded, new_room_zplane_draft(expanded, "MachineRoom", plane))
        self.assertEqual(tuple(p.index for r in parse_document(expanded).rooms
                               if r.name == "MachineRoom" for p in r.zplanes), tuple(range(1, 10)))
        self.assertEqual(tuple(value for _, value in transfer_plane_choices(
            expanded, "Harbor", "MachineRoom", "SpeakerHarborMaster")), (0, 1, 2, 3, 4))
        from adventure_studio.studio_sequences import append_sequence_step
        from adventure_studio.scumm_project import TransferActorZClipStep
        valid = append_sequence_step(expanded, "Harbor", "HarborNote", "Pull", kind,
                                    "SpeakerHarborMaster", None, "MachineRoom", 4, 200, 120)
        self.assertEqual(parse_document(valid).interaction_sequences[-1].steps,
                         (TransferActorZClipStep("SpeakerHarborMaster", "MachineRoom", 200, 120, 4),))
        with self.assertRaises(ValueError):
            append_sequence_step(expanded, "Harbor", "HarborNote", "Pull", kind,
                                 "SpeakerHarborMaster", None, "MachineRoom", 5, 200, 120)
        self.assertEqual(action_movement_click_position(raw, "MachineRoom", kind, (200, 120)), (200, 120))
        room = next(r for r in parse_document(raw).rooms if r.name == "MachineRoom")
        with self.assertRaises(ValueError):
            action_movement_click_position(raw, "MachineRoom", kind, (room.geometry.room_width, 120))
        baseline = render_action_movement_preview(raw, "MachineRoom", kind, (200, 120))
        masked = render_action_movement_preview(raw, "MachineRoom", kind, (200, 120), plane=1)
        self.assertEqual(masked.size, (room.geometry.room_width, room.geometry.room_height))
        self.assertEqual(masked.getpixel((200, 120)), (255, 255, 255))
        self.assertNotEqual(masked.getpixel((190, 120)), baseline.getpixel((190, 120)))
        validate_action_movement_draft("MachineRoom", kind, 200, 120, ("MachineRoom", 200, 120))
        with self.assertRaises(ValueError):
            validate_action_movement_draft("Workshop", kind, 200, 120, ("MachineRoom", 200, 120))

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_visual_movement_target_stays_in_sequence_room(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, action_movement_click_position,
            render_action_movement_preview, validate_action_movement_draft)
        from adventure_studio.scumm_project import parse_document

        raw = compose_story_project(SAMPLE)
        room = next(r for r in parse_document(raw).rooms if r.name == "Harbor")
        for kind in ("Actor laufen lassen", "Actor versetzen"):
            point = action_movement_click_position(raw, "Harbor", kind, (144, 130))
            self.assertEqual(point, (144, 130))
            image = render_action_movement_preview(raw, "Harbor", kind, point)
            self.assertEqual(image.size, (room.geometry.room_width, room.geometry.room_height))
            self.assertEqual(image.getpixel(point), (255, 255, 255))
            validate_action_movement_draft("Harbor", kind, *point, ("Harbor", *point))
            validate_action_movement_draft("Cellar", kind, *point, None)
            for stale in (("Cellar", *point), ("Harbor", 145, 130)):
                with self.assertRaises(ValueError):
                    validate_action_movement_draft("Harbor", kind, *point, stale)
            for invalid in ((-1, 0), (0, room.geometry.room_height), (room.geometry.room_width, 0),
                            (True, 20), (20.5, 50), (20,)):
                with self.subTest(kind=kind, point=invalid), self.assertRaises(ValueError):
                    action_movement_click_position(raw, "Harbor", kind, invalid)
        self.assertIsNone(render_action_movement_preview(raw, "Harbor", "Actor Sprechtext-Position"))
        with self.assertRaises(ValueError):
            action_movement_click_position(raw, "Harbor", "Actor Sprechtext-Position", (20, 20))

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_ego_start_preview_and_click_preserve_camera_plan(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, author_room_camera_plan, room_camera_form_values,
            ego_start_click_position, render_ego_start_preview)
        from adventure_studio.scumm_project import parse_document

        raw = compose_story_project(SAMPLE)
        raw = author_room_camera_plan(raw, "Harbor", 60, 100, "follow_ego", True)
        room = next(r for r in parse_document(raw).rooms if r.name == "Harbor")
        preview = render_ego_start_preview(raw, "Harbor", (84, 100))
        self.assertEqual(preview.size, (room.geometry.room_width, room.geometry.room_height))
        self.assertEqual(preview.getpixel((60, 100)), (255, 190, 60))
        self.assertEqual(preview.getpixel((84, 100)), (255, 255, 255))
        self.assertEqual(ego_start_click_position(raw, "Harbor", (0, 0)), (0, 0))
        for point in ((-1, 0), (0, room.geometry.room_height), (room.geometry.room_width, 0),
                      (True, 20), (20.5, 50), (20,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                ego_start_click_position(raw, "Harbor", point)
        with self.assertRaises(ValueError):
            ego_start_click_position(raw, "Missing", (100, 100))
        self.assertEqual(room_camera_form_values(raw, "Harbor"), (60, 100, "follow_ego", True))
        x, y = ego_start_click_position(raw, "Harbor", (84, 100))
        edited = author_room_camera_plan(raw, "Harbor", x, y, "follow_ego", True)
        self.assertEqual(room_camera_form_values(compose_story_project(SAMPLE, edited), "Harbor"),
                         (84, 100, "follow_ego", True))

    @unittest.skipUnless(find_spec("PIL"), "Pillow unavailable")
    def test_actor_placement_preview_uses_destination_world_pixels(self):
        from adventure_studio.studio_sequences import (
            compose_story_project, actor_placement_click_position, render_actor_placement_preview)
        from adventure_studio.studio_actors import move_actor
        from adventure_studio.scumm_project import parse_document

        story = (Path(__file__).resolve().parents[1] / "examples/lighthouse_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        actor_id = "SpeakerHarborMaster"
        raw = move_actor(raw, actor_id, "Harbor", 160, 130, "W")
        original = parse_document(raw)
        room = original.rooms[0]
        self.assertEqual(room.name, "Harbor")
        preview = render_actor_placement_preview(raw, actor_id, "Harbor", (168, 130))
        self.assertEqual(preview.size, (room.geometry.room_width, room.geometry.room_height))
        self.assertEqual(preview.getpixel((160, 130)), (255, 190, 60))
        self.assertEqual(preview.getpixel((168, 130)), (255, 255, 255))
        self.assertEqual(actor_placement_click_position(raw, actor_id, "Harbor", (0, 0)), (0, 0))
        self.assertEqual(actor_placement_click_position(raw, actor_id, "Harbor",
                         (room.geometry.room_width - 1, room.geometry.room_height - 1)),
                         (room.geometry.room_width - 1, room.geometry.room_height - 1))
        for point in ((-1, 0), (0, room.geometry.room_height), (room.geometry.room_width, 0),
                      (True, 20), (20.5, 50), (20,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                actor_placement_click_position(raw, actor_id, "Harbor", point)
        with self.assertRaises(ValueError):
            actor_placement_click_position(raw, "Missing", "Harbor", (100, 100))
        with self.assertRaises(ValueError):
            actor_placement_click_position(raw, actor_id, "Missing", (100, 100))
        self.assertEqual(parse_document(raw), original)

    def test_consolidation_removes_placement_with_unused_pickup(self):
        from dataclasses import replace
        from adventure_studio.story import Item
        from adventure_studio.story_changes import PutEntity, edit_story

        original = parse_story_document(SAMPLE)
        with_unused = replace(original, items=(*original.items,
                                              Item("Extra", "Extra", "Unused pickup", "Harbor")),
                              placements=(Placement("Extra", 80, 80),))
        updated, report = edit_story(with_unused, (PutEntity("scene", original.scenes[0]),))
        self.assertFalse(any(item.id == "Extra" for item in updated.items))
        self.assertEqual(updated.placements, ())
        self.assertIn("Extra", report.consolidated)
        self.assertTrue(any(change.kind == "placement" and change.id == "Extra"
                            and change.after is None for change in report.changes))


if __name__ == "__main__":
    unittest.main()

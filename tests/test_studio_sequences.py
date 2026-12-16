"""The editor changes the same native project that its compiler consumes."""

import unittest
import tempfile
import importlib.util
from pathlib import Path
from zipfile import ZipFile

from adventure_studio.scumm_assets import scrolling_fixture, destination_fixture
from adventure_studio.music_demo import original_midi_theme
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.scumm_costume_probe import gesture_fixture
from adventure_studio.scumm_project import ActorAsset, GameDocument, canonical_json, parse_document
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_sequences import (append_sequence_step, append_selected_sequence_step,
                                                modify_sequence_step,
                                                replace_sequence_step, sequence_step_fields,
                                                sequence_condition_fields, set_sequence_condition,
                                                duplicate_sequence_variant,
                                                project_choices, sequence_choices, sequence_steps,
                                                compose_story_project)
from adventure_studio.studio_sequences import (import_room_music, import_room_sound,
                                                set_sequence_skippable,
                                                edit_voice_variant, set_default_voice_language)
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_actors import (add_actor, create_costume, move_actor,
                                           add_costume_frame, set_costume_animation,
                                           costume_frame_names, set_costume_speaking_pose,
                                           set_costume_direction_speaking_pose,
                                           set_costume_direction_speaking_sequence,
                                           costume_direction_speaking_frame,
                                           costume_timeline_images, edit_costume_timeline,
                                           render_costume_preview, set_actor_initial_animation)
from test_scumm_toolchain import fake_upstream


class NativeSequenceEditorTests(unittest.TestCase):
    def test_walkbox_geometry_refresh_preserves_draft_on_unrelated_changes(self):
        from adventure_studio.studio_sequences import (
            refresh_walkbox_geometry_selection, author_room_walkbox,
            new_room_zplane_draft, commit_room_zplane_draft,
        )

        raw = canonical_json(GameDocument("geometry_draft", (scrolling_fixture(), destination_fixture())))
        context, corners = refresh_walkbox_geometry_selection(raw, "Cellar", 1, None)
        self.assertEqual(corners, "")
        self.assertIsNone(refresh_walkbox_geometry_selection(raw, "Cellar", 1, context))
        updated = commit_room_zplane_draft(raw, new_room_zplane_draft(raw, "Harbor", 1))
        self.assertIsNone(refresh_walkbox_geometry_selection(updated, "Cellar", 1, context))
        saved = author_room_walkbox(updated, "Cellar", 1, "40,80; 180,80; 180,140")
        next_context, corners = refresh_walkbox_geometry_selection(saved, "Cellar", 1, context)
        self.assertEqual(corners, "40,80; 180,80; 180,140")
        self.assertIsNone(refresh_walkbox_geometry_selection(saved, "Cellar", 1, next_context))
        self.assertEqual(refresh_walkbox_geometry_selection(saved, "Harbor", 1, next_context)[1], "")

    def test_walkbox_mask_refresh_only_for_changed_assignment_or_selection(self):
        from adventure_studio.studio_sequences import (
            refresh_walkbox_mask_selection, author_room_walkbox,
            new_room_zplane_draft, commit_room_zplane_draft, author_room_walkbox_zplane,
        )

        raw = canonical_json(GameDocument("mask_assignment", (scrolling_fixture(), destination_fixture())))
        raw = author_room_walkbox(raw, "Harbor", 1, "0,70; 110,70; 110,150; 0,150")
        context, mask = refresh_walkbox_mask_selection(raw, "Harbor", 1, None)
        self.assertEqual(mask, 0)
        # Committing a new room mask does not change the stored walkbox
        # assignment and must not overwrite a newly typed layer value.
        saved = commit_room_zplane_draft(raw, new_room_zplane_draft(raw, "Harbor", 1))
        self.assertIsNone(refresh_walkbox_mask_selection(saved, "Harbor", 1, context))
        assigned = author_room_walkbox_zplane(saved, "Harbor", 1, 1)
        updated, mask = refresh_walkbox_mask_selection(assigned, "Harbor", 1, context)
        self.assertEqual(mask, 1)
        self.assertIsNone(refresh_walkbox_mask_selection(assigned, "Harbor", 1, updated))
        self.assertEqual(refresh_walkbox_mask_selection(assigned, "Harbor", 2, updated)[1], None)
        self.assertEqual(refresh_walkbox_mask_selection(assigned, "Cellar", 1, updated)[1], None)

    def test_box_route_refresh_ignores_duplicate_snapshot_but_reloads_changes(self):
        from adventure_studio.studio_sequences import (
            refresh_room_box_connections, author_room_walkbox,
            author_room_box_connections,
        )

        raw = canonical_json(GameDocument("box_refresh", (scrolling_fixture(), destination_fixture())))
        raw = author_room_walkbox(raw, "Harbor", 1, "0,70; 110,70; 110,150; 0,150")
        raw = author_room_walkbox(raw, "Harbor", 2, "110,70; 240,70; 240,150; 110,150")
        context, text, note, choices = refresh_room_box_connections(raw, "Harbor", None)
        self.assertEqual((text, choices), ("", [1, 2]))
        # Another event from the same load may not clear a typed 1-2 draft.
        self.assertIsNone(refresh_room_box_connections(raw, "Harbor", context))
        saved = author_room_box_connections(raw, "Harbor", "1-2")
        updated, text, note, choices = refresh_room_box_connections(saved, "Harbor", context)
        self.assertEqual(text, "1-2")
        self.assertIsNone(refresh_room_box_connections(saved, "Harbor", updated))
        extended = author_room_walkbox(saved, "Harbor", 3, "240,70; 639,70; 639,150; 240,150")
        self.assertEqual(refresh_room_box_connections(extended, "Harbor", updated)[1], "1-2")
        self.assertEqual(refresh_room_box_connections(extended, "Cellar", updated)[1], "")

    def test_room_mask_refresh_ignores_duplicate_selection_but_reloads_changes(self):
        from adventure_studio.studio_sequences import (
            refresh_room_zplane_selection, new_room_zplane_draft,
            paint_room_zplane_draft, commit_room_zplane_draft,
        )

        raw = canonical_json(GameDocument("mask_refresh", (scrolling_fixture(), destination_fixture())))
        context, initial = refresh_room_zplane_selection(raw, "Harbor", 1, None)
        self.assertIsNone(initial)
        draft = new_room_zplane_draft(raw, "Harbor", 1)
        draft = paint_room_zplane_draft(raw, draft, (20, 20), 0, True)
        # A duplicate asynchronous room/state notification must not replace
        # the new or painted draft with the still-empty stored mask.
        self.assertIsNone(refresh_room_zplane_selection(raw, "Harbor", 1, context))
        other, _ = refresh_room_zplane_selection(raw, "Cellar", 1, context)
        self.assertNotEqual(other, context)
        self.assertIsNotNone(refresh_room_zplane_selection(raw, "Harbor", 2, context))
        saved = commit_room_zplane_draft(raw, draft)
        updated, loaded = refresh_room_zplane_selection(saved, "Harbor", 1, context)
        self.assertNotEqual(updated, context)
        self.assertEqual(loaded, ("Harbor", 1, draft[3], draft[3]))
        self.assertIsNone(refresh_room_zplane_selection(saved, "Harbor", 1, updated))
        # Explicit reset can bypass the previous context.
        self.assertEqual(refresh_room_zplane_selection(saved, "Harbor", 1, None)[1], loaded)

    def test_free_exit_connections_roundtrip_and_validation(self):
        from dataclasses import replace
        import json
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.studio_service import add_decoration
        from adventure_studio.studio_sequences import author_exit_connection, author_exit_position

        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
        for room, object_id in (("Harbor", "Passage"), ("Cellar", "ReturnPassage"),
                                ("Harbor", "SidePassage")):
            story = add_decoration(story, room, object_id, object_id, "A passage.").story_json
        original = compose_story_project(story)
        self.assertNotIn("authored_exit_connection", original)
        raw = author_exit_connection(original, "Harbor", "Passage", "Cellar")
        raw = author_exit_connection(raw, "Cellar", "ReturnPassage", "Harbor")
        raw = author_exit_connection(raw, "Harbor", "SidePassage", "Archive")
        restored_story, restored = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(compose_story_project(restored_story, restored), raw)
        project = parse_document(raw)
        for room, before in zip(project.rooms, parse_document(original).rooms):
            self.assertEqual(room.use_rules, before.use_rules)
            for h, previous in zip(room.hotspots, before.hotspots):
                self.assertEqual(replace(h, exit_destination=previous.exit_destination,
                                         authored_exit_connection=False), previous)
        self.assertIn("startRoom(Cellar);", scummc_room_source(project.rooms[0]))
        self.assertIn("startRoom(Harbor);", scummc_room_source(project.rooms[1]))
        changed = author_exit_connection(raw, "Harbor", "Passage", "Archive")
        passage = next(h for h in parse_document(changed).rooms[0].hotspots if h.id == "Passage")
        self.assertEqual(passage.exit_destination, "Archive")
        self.assertEqual(compose_story_project(story, changed), changed)
        for room, object_id, destination in (("Harbor", "Door", "Archive"),
                ("Harbor", "Key", "Cellar"), ("Cellar", "Back2", None),
                ("Harbor", "Missing", "Cellar"), ("Harbor", "Passage", "Harbor"),
                ("Harbor", "Passage", "Missing")):
            with self.assertRaises(ValueError):
                author_exit_connection(raw, room, object_id, destination)
        with_arrival = author_exit_position(raw, "Harbor", "Passage", 80, 100,
                                            arrival_position=(400, 88))
        with self.assertRaisesRegex(ValueError, "Ankunftskoordinaten"):
            author_exit_connection(with_arrival, "Harbor", "Passage", "Archive")
        removed = author_exit_connection(with_arrival, "Harbor", "Passage", None)
        passage = next(h for h in parse_document(removed).rooms[0].hotspots if h.id == "Passage")
        self.assertFalse(passage.authored_exit_connection or passage.authored_exit_position)
        self.assertIsNone(passage.exit_destination)
        self.assertIsNone(passage.arrival_position)
        self.assertEqual(compose_story_project(story, removed),
                         author_exit_connection(raw, "Harbor", "Passage", None))
        malformed = json.loads(original)
        next(h for h in malformed["rooms"][0]["hotspots"] if h["id"] == "Passage")["authored_exit_connection"] = True
        with self.assertRaises(ValueError):
            parse_document(json.dumps(malformed))
        from adventure_studio.story_changes import DeleteEntity, edit_story
        missing, _ = edit_story(parse_story_document(story), (DeleteEntity("item", "Passage"),))
        with self.assertRaisesRegex(ValueError, "Story removed authored exit"):
            compose_story_project(canonical_story_json(missing), raw)

    def test_exit_arrival_roundtrip_and_destination_bounds(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_project import export_document
        from adventure_studio.studio_sequences import author_exit_position

        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
        raw = compose_story_project(story)
        raw = author_exit_position(raw, "Harbor", "Door", 480, 80, arrival_position=(400, 88))
        raw = author_exit_position(raw, "Archive", "Back3", 152, 80, arrival_position=(440, 128))
        raw = author_exit_position(raw, "Harbor", "Door", 472, 80)
        restored_story, restored = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(compose_story_project(restored_story, restored), raw)
        project = parse_document(raw)
        harbor, cellar, archive = project.rooms
        self.assertEqual(next(h for h in harbor.hotspots if h.id == "Door").arrival_position, (400, 88))
        self.assertEqual(next(h for h in archive.hotspots if h.id == "Back3").arrival_position, (440, 128))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            export_document(project, root)
            source = (root / "Harbor.scc").read_text()
            self.assertIn("if(getObjectState(objA) == 2) {\n                ASArrivalX = 401;\n                ASArrivalY = 88;\n                startRoom(Cellar);", source)
            self.assertIn("ASArrivalX = 441;\n            ASArrivalY = 128;\n            startRoom(Cellar);", (root / "Archive.scc").read_text())
            target = (root / "Cellar.scc").read_text()
            self.assertIn("putActorAt(VAR_EGO, ASArrivalX - 1, ASArrivalY, Cellar);", target)
            self.assertIn("ASArrivalX = 0;", target)
            self.assertIn("putActorAt(VAR_EGO, 60, 100, Cellar);", target)
            self.assertNotIn("ASArrival", scummc_room_source(cellar))
        for invalid in ((640, 88), (400, 200), (-1, 88), (True, 88), (400,), (400, 88.5)):
            with self.assertRaises(ValueError):
                author_exit_position(raw, "Harbor", "Door", 472, 80, arrival_position=invalid)
        cleared = author_exit_position(raw, "Harbor", "Door", 472, 80, arrival_position=None)
        self.assertIsNone(next(h for h in parse_document(cleared).rooms[0].hotspots if h.id == "Door").arrival_position)
        self.assertNotIn("ASArrivalX", scummc_room_source(parse_document(cleared).rooms[0]))
        zero = author_exit_position(cleared, "Harbor", "Door", 472, 80, arrival_position=(0, 0))
        self.assertIn("ASArrivalX = 1;", scummc_room_source(parse_document(zero).rooms[0]))

    def test_authored_exit_position_roundtrip(self):
        from dataclasses import replace
        import json
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.studio_sequences import author_exit_position

        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
        original = parse_document(compose_story_project(story))
        raw = canonical_json(original)
        raw = author_exit_position(raw, "Harbor", "Door", 480, 80)
        raw = author_exit_position(raw, "Cellar", "Back2", 144, 80)
        raw = author_exit_position(raw, "Archive", "Back3", 152, 80)
        saved = canonical_studio_project(story, raw)
        restored_story, restored = parse_studio_project(saved)
        self.assertEqual(compose_story_project(restored_story, restored), raw)
        project = parse_document(raw)
        for room, initial in zip(project.rooms, original.rooms):
            self.assertEqual(room.use_rules, initial.use_rules)
            for h, before in zip(room.hotspots, initial.hotspots):
                if h.authored_exit_position:
                    self.assertEqual(replace(h, x=before.x, y=before.y,
                                             authored_exit_position=False), before)
                    self.assertIn(f"object {h.id} {{\n        x = {h.x};\n        y = {h.y};",
                                  scummc_room_source(room))
                else:
                    self.assertEqual(h, before)
        for x, y in ((-1, 80), (625, 80), (480, 185), (480.5, 80), (True, 80)):
            with self.assertRaises(ValueError):
                author_exit_position(raw, "Harbor", "Door", x, y)
        for room, hotspot in (("Missing", "Door"), ("Harbor", "Key"), ("Harbor", "Missing")):
            with self.assertRaises(ValueError):
                author_exit_position(raw, room, hotspot, 480, 80)
        malformed = json.loads(raw)
        next(h for h in malformed["rooms"][0]["hotspots"] if h["id"] == "Key")["authored_exit_position"] = True
        with self.assertRaisesRegex(ValueError, "Authored exit position"):
            parse_document(json.dumps(malformed))
        self.assertNotIn("authored_exit_position", canonical_json(original))

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for PNG import")
    def test_authored_background_roundtrip(self):
        from dataclasses import replace
        import json
        from PIL import Image
        from adventure_studio.scumm_assets import write_room_sources
        from adventure_studio.studio_sequences import (
            import_room_background, import_room_zplane, author_room_walkbox,
            import_object_third_image, import_object_zplane)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        original = parse_document(raw)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            png = root / "room.png"
            mask = root / "mask.png"
            Image.new("L", (640, 200), 255).save(mask)
            raw = import_room_zplane(raw, "Harbor", 1, str(mask))
            raw = import_room_zplane(raw, "Cellar", 1, str(mask))
            raw = author_room_walkbox(raw, "Harbor", 1, "0,70; 639,70; 639,150; 0,150")
            Image.new("RGB", (16, 16), original.rooms[0].palette[2]).save(png)
            raw = import_object_third_image(raw, "Harbor", "Door", str(png))
            Image.new("L", (16, 16), 255).save(mask)
            for layer in (1, 2, 3, 4):
                raw = import_object_zplane(raw, "Harbor", "Door", str(mask), 3, layer)
            before = parse_document(raw)
            color = (12, 34, 56)
            Image.new("RGB", (640, 200), color).save(png)
            raw = import_room_background(raw, "Harbor", str(png))
            imported = parse_document(raw)
            room = imported.rooms[0]
            self.assertTrue(room.authored_background)
            self.assertEqual(room.palette[:len(before.rooms[0].palette)], before.rooms[0].palette)
            self.assertEqual(set(room.pixels), {room.palette.index(color)})
            self.assertEqual(replace(room, pixels=before.rooms[0].pixels,
                                     palette=before.rooms[0].palette, authored_background=False),
                             before.rooms[0])
            self.assertEqual(imported.rooms[1:], before.rooms[1:])
            Image.new("RGB", (640, 200), (98, 76, 54)).save(png)
            raw = import_room_background(raw, "Cellar", str(png))
            composed = compose_story_project(story, raw)
            combined = canonical_studio_project(story, raw)
            self.assertEqual(set(json.loads(combined)["native"]["room_overrides"]),
                             {"Harbor", "Cellar"})
            restored_story, restored = parse_studio_project(combined)
            self.assertEqual(parse_document(restored), parse_document(composed))
            self.assertEqual(compose_story_project(restored_story, restored), composed)
            self.assertEqual(canonical_studio_project(restored_story, restored), combined)
            self.assertEqual(parse_document(restored).rooms[2], original.rooms[2])
            bmp, _ = write_room_sources(parse_document(restored).rooms[0], root)
            with Image.open(bmp) as image:
                self.assertEqual(image.convert("RGB").getpixel((0, 0)), color)
            Image.new("RGB", (8, 8), color).save(png)
            with self.assertRaises(ValueError):
                import_room_background(raw, "Harbor", str(png))
            Image.new("RGBA", (640, 200), (*color, 0)).save(png)
            with self.assertRaises(ValueError):
                import_room_background(raw, "Harbor", str(png))
            image = Image.new("RGB", (640, 200))
            for i in range(257):
                image.putpixel((i, 0), (i % 256, i // 256, 17))
            image.save(png)
            with self.assertRaisesRegex(ValueError, "256"):
                import_room_background(raw, "Harbor", str(png))
            Image.new("I;16", (640, 200), 500).save(png)
            with self.assertRaisesRegex(ValueError, "8 Bit"):
                import_room_background(raw, "Harbor", str(png))
            Image.new("RGB", (640, 200), color).save(png, format="BMP")
            with self.assertRaises(ValueError):
                import_room_background(raw, "Harbor", str(png))
            malformed = json.loads(combined)
            malformed["native"]["room_overrides"]["Harbor"]["authored_background"] = False
            with self.assertRaises(ValueError):
                parse_studio_project(json.dumps(malformed))

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for PNG import")
    def test_extend_room_background_roundtrip(self):
        import json
        from PIL import Image
        from adventure_studio.scumm_assets import write_room_sources
        from adventure_studio.studio_sequences import (
            import_room_background, import_room_zplane, author_room_walkbox, author_room_camera_plan)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            png = root / "room.png"
            Image.new("L", (640, 200), 255).save(png)
            raw = import_room_zplane(raw, "Harbor", 1, str(png))
            raw = author_room_walkbox(raw, "Harbor", 1, "0,70; 639,70; 639,150; 0,150")
            before = parse_document(raw)
            color = (18, 166, 111)
            Image.new("RGB", (960, 200), color).save(png)
            with self.assertRaises(ValueError):
                import_room_background(raw, "Harbor", str(png))
            raw = import_room_background(raw, "Harbor", str(png), expand_width=True)
            extended = parse_document(raw)
            room = extended.rooms[0]
            self.assertEqual(room.geometry.room_width, 960)
            self.assertEqual(room.hotspots, before.rooms[0].hotspots)
            self.assertEqual(room.walkboxes, before.rooms[0].walkboxes)
            self.assertEqual(room.zplanes[0].pixels, (bytes([1]) * 640 + bytes(320)) * 200)
            self.assertEqual(extended.rooms[1:], before.rooms[1:])
            raw = author_room_walkbox(raw, "Harbor", 2, "640,70; 959,70; 959,150; 640,150")
            raw = author_room_camera_plan(raw, "Harbor", 700, 100, "set:800", True)
            saved = canonical_studio_project(story, raw)
            restored_story, restored = parse_studio_project(saved)
            self.assertEqual(compose_story_project(restored_story, restored), compose_story_project(story, raw))
            self.assertEqual(canonical_studio_project(restored_story, restored), saved)
            room = parse_document(restored).rooms[0]
            self.assertEqual(room.geometry.room_width, 960)
            self.assertEqual(room.ego_start_x, 700)
            self.assertEqual(room.camera_cues[0].x, 800)
            self.assertEqual(room.walkboxes[1].corners[2][0], 959)
            bmp, _ = write_room_sources(room, root)
            with Image.open(bmp) as image:
                self.assertEqual(image.size, (960, 200))
                self.assertEqual(image.convert("RGB").getpixel((959, 30)), color)
            for size in ((640, 200), (961, 200), (968, 201), (3288, 200)):
                Image.new("RGB", size, color).save(png)
                with self.subTest(size=size), self.assertRaises(ValueError):
                    import_room_background(raw, "Harbor", str(png), expand_width=True)
            data = json.loads(saved)
            data["native"]["room_overrides"]["Harbor"]["geometry"]["height"] = 208
            with self.assertRaises(ValueError):
                parse_studio_project(json.dumps(data))

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for PNG import")
    def test_third_object_image_roundtrip_and_native_state(self):
        from PIL import Image
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import import_object_third_image
        raw = canonical_json(GameDocument("ThirdImage", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as directory:
            png = Path(directory) / "third.png"
            Image.new("RGB", (16, 16), (70, 130, 190)).save(png)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Harbor", "Door", "Close",
                                     "Objektzustand setzen", None, None, "Door", 3)
            updated = import_object_third_image(raw, "Harbor", "Door", str(png))
            updated = append_sequence_step(updated, "Harbor", "Door", "Close",
                                           "Objektzustand setzen", None, None, "Door", 3)
            updated = set_sequence_skippable(updated, "Harbor|Door|Close", True)
            doc = parse_document(updated)
            self.assertEqual(canonical_json(doc), updated)
            room = doc.rooms[0]
            door = next(h for h in room.hotspots if h.id == "Door")
            self.assertEqual(door.third_sprite_pixels, bytes(256))
            self.assertEqual(door.open_sprite_pixels, scrolling_fixture().hotspots[1].open_sprite_pixels)
            # The integrated puzzle workflow permits IM03 in either object guard.
            from adventure_studio.studio_sequences import set_sequence_condition
            guarded = set_sequence_condition(updated, "Harbor|Door|Close", "Door", 3,
                                             "==", "Door", 3, "==", "and")
            guarded_doc = parse_document(guarded)
            self.assertEqual(canonical_json(guarded_doc), guarded)
            guarded_source = inject_interaction_sequences(scummc_room_source(room), "Harbor",
                guarded_doc.interaction_sequences, doc.actors, doc.costumes, room)
            self.assertIn("(getObjectState(Door) == 3) && (getObjectState(Door) == 3)", guarded_source)
            source = inject_interaction_sequences(scummc_room_source(room), "Harbor",
                doc.interaction_sequences, doc.actors, doc.costumes, room)
            self.assertIn("DoorThird.bmp", source)
            for branch in source.split("} override {", 1):
                self.assertRegex(branch, r"setObjectState\(Door,\s*3\)")
            Image.new("RGB", (16, 16), (1, 2, 3)).save(png)
            with self.assertRaises(ValueError):
                import_object_third_image(updated, "Harbor", "Door", str(png))

    def test_directional_png_speaking_pose_preserves_other_directions_and_native_slots(self):
        if importlib.util.find_spec("PIL") is None:
            self.skipTest("PNG import requires the optional Studio Pillow dependency")
        from PIL import Image
        from adventure_studio.scumm_costume import costume_source
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "stand.png"
            second = Path(directory) / "north.png"
            Image.new("RGBA", (8, 8), (20, 70, 160, 255)).save(first)
            Image.new("RGBA", (8, 8), (220, 40, 30, 255)).save(second)
            raw = canonical_json(GameDocument("Facing", (scrolling_fixture(), destination_fixture())))
            raw = create_costume(raw, str(first), "Speaker")
            raw = add_costume_frame(raw, "Speaker", str(second), "NorthPose")
            raw = set_costume_speaking_pose(raw, "Speaker", "Pose0")
            raw = set_costume_direction_speaking_pose(raw, "Speaker", "N", "NorthPose")
            costume = parse_document(raw).costumes[0]
            for name, index in (("stand", 12), ("talk_start", 16),
                                ("talk_stop", 20), ("gesture", 24)):
                animation = next(item for item in costume.animations if item.name == name)
                self.assertEqual(animation.index, index)
                frames = {item.direction: item.commands for item in animation.directions}
                self.assertEqual(frames["N"], ("NorthPose",) if name in ("gesture", "talk_start")
                                 else ("Pose0",))
                self.assertEqual(frames["S"], ("Pose0",))
            self.assertEqual(costume_direction_speaking_frame(raw, "Speaker", "N"), "NorthPose")
            self.assertEqual(costume_direction_speaking_frame(raw, "Speaker", "E"), "Pose0")

            self.assertIn("NorthPose", costume_source(costume))
            self.assertEqual(parse_document(canonical_json(parse_document(raw))).costumes[0], costume)
            with self.assertRaisesRegex(ValueError, "vorhandenes Costume-Frame"):
                set_costume_direction_speaking_pose(raw, "Speaker", "W", "Missing")

            animated = set_costume_direction_speaking_sequence(
                raw, "Speaker", "N", "NorthPose, Pose0, NorthPose")
            asset = parse_document(animated).costumes[0]
            for animation_name in ("gesture", "talk_start"):
                animation = next(item for item in asset.animations if item.name == animation_name)
                directions = {item.direction: item for item in animation.directions}
                self.assertEqual(directions["N"].commands, ("NorthPose", "Pose0", "NorthPose"))
                self.assertTrue(directions["N"].loop)
                self.assertEqual(directions["E"].commands, ("Pose0",))
            self.assertIsNone(costume_direction_speaking_frame(animated, "Speaker", "N"))
            for animation_name in ("stand", "talk_stop"):
                self.assertEqual(next(item for item in asset.animations if item.name == animation_name),
                                 next(item for item in costume.animations if item.name == animation_name))
            self.assertIn("N = { body(NorthPose, Pose0, NorthPose) }", costume_source(asset))
            self.assertEqual(parse_document(canonical_json(parse_document(animated))).costumes[0], asset)
            for invalid in ("", "NorthPose, Missing", "NorthPose, "):
                with self.assertRaises(ValueError):
                    set_costume_direction_speaking_sequence(raw, "Speaker", "N", invalid)

    def test_transfer_gameplay_modes_use_distinct_costume_resource_names(self):
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        modes = ({}, {"profiles": True}, {"profiles": True, "entry_restore": True},
                 {"dynamic": True}, {"restore_profile": True}, {"walk": True}, {"animation": True}, {"facing": True}, {"camera": True}, {"position": True})
        names = set()
        with tempfile.TemporaryDirectory() as directory:
            for variant in ("masked", "transparent"):
                for index, mode in enumerate(modes):
                    root = Path(directory) / f"{variant}-{index}"
                    doc = parse_document(author_transfer_project(root, variant, **mode))
                    actor = next(a for a in doc.actors if a.id == ACTOR_IDS[0])
                    self.assertNotIn(actor.costume, names)
                    names.add(actor.costume)
        self.assertEqual(len(names), 20)





    def test_transferred_actor_position_uses_native_room_presence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            actor = ACTOR_IDS[0]
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor versetzen", actor, None, None, None, 140, 85)
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(r for r in doc.rooms if r.name == "Cellar")
            seq = next(s for s in doc.interaction_sequences
                       if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (seq,), doc.actors, doc.costumes, room)
            for code in native.split("} override {", 1):
                self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", code)
                self.assertIn(f"putActorAt({actor}, 140, 85, Cellar);", code)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor versetzen", ACTOR_IDS[1], None, None, None, 140, 85)

    def test_transferred_actor_camera_authoring_roundtrip(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        from adventure_studio.studio_sequences import sequence_step_fields, sequence_steps
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            actor = ACTOR_IDS[0]
            for kind, actor_id, x in (("Kamera folgt Actor", actor, None),
                                       ("Auf Kamera warten", None, None),
                                       ("Kamera schwenken", None, 160),
                                       ("Auf Kamera warten", None, None)):
                raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                           kind, actor_id, None, None, None, x)
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            identity = "Cellar|R06TransferReturn|Open"
            self.assertEqual(sequence_step_fields(raw, identity, 0)[:2], ("Kamera folgt Actor", actor))
            self.assertEqual(sequence_step_fields(raw, identity, 2)[5], 160)
            self.assertEqual(len(sequence_steps(raw, identity)), 4)
            room = next(r for r in doc.rooms if r.name == "Cellar")
            seq = next(s for s in doc.interaction_sequences
                       if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (seq,), doc.actors, doc.costumes, room)
            normal, override = native.split("} override {", 1)
            self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", normal)
            self.assertIn(f"cameraFollowActor({actor});", normal)
            self.assertIn("panCameraTo(160);", normal)
            self.assertEqual(normal.count("waitForCamera();"), 2)
            self.assertIn("panCameraTo(160);", override)
            self.assertIn("waitForCamera();", override)
            self.assertNotIn("cameraFollowActor(", override)
            from dataclasses import replace
            # A final follow plus an authored camera wait must also settle
            # on Escape, while a follow without a wait remains asynchronous.
            for steps, expect_wait in ((seq.steps[:2], True), (seq.steps[:1], False)):
                follow_native = inject_interaction_sequences(
                    scummc_room_source(room), "Cellar",
                    (replace(seq, steps=steps),), doc.actors, doc.costumes, room)
                _, follow_override = follow_native.split("} override {", 1)
                self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", follow_override)
                self.assertIn(f"cameraFollowActor({actor});", follow_override)
                self.assertEqual("waitForCamera();" in follow_override, expect_wait)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Kamera folgt Actor", ACTOR_IDS[1], None, None, None)

    def test_sequence_room_transition_declares_destination_without_exit_hotspot(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        harbor = scrolling_fixture()
        harbor = replace(harbor, hotspots=tuple(replace(h, exit_destination=None)
                                               for h in harbor.hotspots), use_rules=())
        raw = canonical_json(GameDocument("SequenceTransition", (harbor, destination_fixture())))
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
                                   "Raum wechseln", None, None, "Cellar", None)
        doc = parse_document(raw)
        native = inject_interaction_sequences(scummc_room_source(harbor), harbor.name,
            doc.interaction_sequences, doc.actors, doc.costumes, harbor)
        self.assertEqual(native.count("room Cellar;"), 1)
        self.assertLess(native.index("room Cellar;"), native.index("startRoom(Cellar);"))

    def test_combined_object_variable_conditions_author_and_export(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import sequence_second_condition_fields
        from adventure_studio.scumm_project import game_variable_names
        raw = canonical_json(GameDocument("Compound", (scrolling_fixture(), destination_fixture())))
        identity = "Harbor|Key|Close"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable setzen", None, None, "var:Quest", 1)
        raw = duplicate_sequence_variant(raw, identity, "Door", 2, "==",
            "var:Count", 5, ">=", "and")
        selected = identity + "|Door|2|==|and|var:Count|>=|5"
        self.assertEqual(sequence_second_condition_fields(raw, selected),
            ("var:Count", 5, ">=", "and"))
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        self.assertEqual(game_variable_names(doc), ("Count", "Quest"))
        room = doc.rooms[0]
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertIn("if((getObjectState(Door) == 2) && (ASGameVar_Count >= 5))", native)
        raw = set_sequence_condition(raw, selected, "Door", 2, "==",
            "var:Count", 5, ">=", "or")
        doc = parse_document(raw)
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertIn("if((getObjectState(Door) == 2) || (ASGameVar_Count >= 5))", native)
        with self.assertRaises(ValueError):
            duplicate_sequence_variant(raw, identity, "Door", 1)
        with self.assertRaises(ValueError):
            set_sequence_condition(raw, identity, "Door", 2, "==",
                "Stairs", 1, "==", "and")

    def test_relative_variable_changes_and_disjoint_numeric_guards(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import sequence_condition_operator
        raw = canonical_json(GameDocument("Counter", (scrolling_fixture(), destination_fixture())))
        identity = "Harbor|Key|Close"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable ändern", None, None, "var:Count", 3)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable ändern", None, None, "var:Count", -1)
        raw = set_sequence_skippable(raw, identity, True)
        raw = duplicate_sequence_variant(raw, identity, "var:Count", 4, "<")
        raw = duplicate_sequence_variant(raw, identity, "var:Count", 4, ">=")
        low = identity + "|var:Count|4|<"
        high = identity + "|var:Count|4|>="
        self.assertEqual(sequence_condition_operator(raw, low), "<")
        self.assertEqual(sequence_condition_operator(raw, high), ">=")
        self.assertEqual(sequence_step_fields(raw, low, 1)[:5],
            ("Spielvariable ändern", None, None, "var:Count", -1))
        with self.assertRaises(ValueError):
            duplicate_sequence_variant(raw, identity, "var:Count", 5, ">")
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        room = doc.rooms[0]
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertEqual(native.count("int ASBefore_Count;"), 1)
        self.assertLess(native.index("int ASBefore_Count;"), native.index("case Close:"))
        self.assertIn("if(ASGameVar_Count < 4)", native)
        self.assertIn("if(ASGameVar_Count >= 4)", native)
        self.assertEqual(native.count("ASBefore_Count = ASGameVar_Count;"), 3)
        self.assertEqual(native.count("ASGameVar_Count = ASBefore_Count;"), 3)
        self.assertEqual(native.count("ASGameVar_Count = ASGameVar_Count + (3);"), 6)
        self.assertEqual(native.count("ASGameVar_Count = ASGameVar_Count + (-1);"), 6)
        absolute = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable setzen", None, None, "var:Count", 10)
        absolute = append_sequence_step(absolute, "Harbor", "Key", "Close",
            "Spielvariable ändern", None, None, "var:Count", -2)
        doc = parse_document(absolute)
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            tuple(s for s in doc.interaction_sequences if s.condition_variable is None),
            doc.actors, doc.costumes, room)
        normal, override = native.split("} override {", 1)
        self.assertNotIn("ASBefore_Count = ASGameVar_Count;", normal)
        self.assertIn("ASGameVar_Count = 10;", override)
        self.assertIn("ASGameVar_Count = ASGameVar_Count + (-2);", override)
        self.assertNotIn("ASGameVar_Count = ASGameVar_Count + (3);", override)

    def test_game_variable_authoring_conditions_and_native_export(self):
        from adventure_studio.scumm_project import game_variable_names
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        raw = canonical_json(GameDocument("QuestVariables", (scrolling_fixture(), destination_fixture())))
        identity = "Harbor|Key|Close"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable setzen", None, None, "var:Quest", 1)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Spielvariable setzen", None, None, "var:Quest", 2)
        raw = replace_sequence_step(raw, identity, 1, "Spielvariable setzen",
            None, None, "var:Quest", 7)
        raw = set_sequence_skippable(raw, identity, True)
        raw = append_sequence_step(raw, "Cellar", "Stairs", "Close",
            "Spielvariable setzen", None, None, "var:Quest", 0)
        raw = duplicate_sequence_variant(raw, "Cellar|Stairs|Close", "var:Quest", 7)
        guarded = "Cellar|Stairs|Close|var:Quest|7"
        raw = replace_sequence_step(raw, guarded, 0, "Spielvariable setzen",
            None, None, "var:Quest", -3)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        self.assertEqual(game_variable_names(doc), ("Quest",))
        self.assertEqual(sequence_condition_fields(raw, guarded), ("var:Quest", 7))
        self.assertEqual(sequence_step_fields(raw, identity, 1)[:5],
            ("Spielvariable setzen", None, None, "var:Quest", 7))
        harbor, cellar = doc.rooms
        native = inject_interaction_sequences(scummc_room_source(harbor), harbor.name,
            doc.interaction_sequences, doc.actors, doc.costumes, harbor)
        normal, override = native.split("} override {", 1)
        self.assertIn("ASGameVar_Quest = 1;", normal)
        self.assertNotIn("ASGameVar_Quest = 1;", override)
        self.assertIn("ASGameVar_Quest = 7;", override)
        branch = inject_interaction_sequences(scummc_room_source(cellar), cellar.name,
            doc.interaction_sequences, doc.actors, doc.costumes, cellar)
        self.assertIn("if(ASGameVar_Quest == 7)", branch)
        self.assertIn("ASGameVar_Quest = -3;", branch)
        self.assertIn("ASGameVar_Quest = 0;", branch)
        removed = modify_sequence_step(raw, identity, 1, "Entfernen")
        self.assertEqual(len(sequence_steps(removed, identity)), 1)
        for target, value in (("Quest", 1), ("var:Bad;Name", 1), ("var:Quest", 32768),
                              ("var:Quest", -32769), ("var:Quest", 1.5)):
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Harbor", "Key", "Close",
                    "Spielvariable setzen", None, None, target, value)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake_upstream(root / "scummc")
            headers = []
            def fake_runner(args, **kwargs):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    for i, arg in enumerate(args):
                        if arg == "-I" and (Path(args[i+1]) / "common.sch").is_file():
                            headers.append((Path(args[i+1]) / "common.sch").read_text())
                    target.write_bytes(b"compiled")
            export_native_project(raw, root / "scummc", root / "variables.zip", fake_runner)
            self.assertTrue(any("int ASGameVar_Quest;" in header for header in headers))

    def test_object_class_author_edit_remove_and_native_escape(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        raw = canonical_json(GameDocument("ObjectClass", (scrolling_fixture(), destination_fixture())))
        identity = "Harbor|Key|Close"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objekt unanklickbar", None, None, "Door", None)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objektklasse setzen", None, None, "Door", 5)
        raw = replace_sequence_step(raw, identity, 1, "Objektklasse setzen",
            None, None, "Door", 6)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objekt anklickbar", None, None, "Door", None)
        raw = set_sequence_skippable(raw, identity, True)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        self.assertEqual(sequence_step_fields(raw, identity, 0)[:5],
            ("Objekt unanklickbar", None, None, "Door", 32))
        self.assertEqual(sequence_step_fields(raw, identity, 1)[:5],
            ("Objektklasse setzen", None, None, "Door", 6))
        room = doc.rooms[0]
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room)
        normal, override = native.split("} override {", 1)
        self.assertIn("setObjectClass(Door,[160]);", normal)
        self.assertNotIn("setObjectClass(Door,[160]);", override)
        for code in (normal, override):
            self.assertIn("setObjectClass(Door,[134]);", code)
            self.assertIn("setObjectClass(Door,[32]);", code)
            self.assertNotIn("setObjectClass(Door,[133]);", code)
        removed = modify_sequence_step(raw, identity, 2, "Entfernen")
        self.assertEqual(len(sequence_steps(removed, identity)), 2)
        for target, value in (("Door", 0), ("Door", 33), ("Door", 2.5), ("Stairs", 6)):
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Harbor", "Key", "Close",
                    "Objektklasse setzen", None, None, target, value)

    def test_object_move_author_edit_remove_and_native_escape(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        raw = canonical_json(GameDocument("MoveObject", (scrolling_fixture(), destination_fixture())))
        identity = "Harbor|Key|Close"
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objektzustand setzen", None, None, "Door", 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objekt versetzen", None, None, "Door", None, 400, 104)
        raw = replace_sequence_step(raw, identity, 1, "Objekt versetzen",
            None, None, "Door", None, 416, 112)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close",
            "Objektzustand setzen", None, None, "Door", 2)
        raw = set_sequence_skippable(raw, identity, True)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        self.assertEqual(sequence_step_fields(raw, identity, 1),
            ("Objekt versetzen", None, None, "Door", 1, 416, 112, "S"))
        room = doc.rooms[0]
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            doc.interaction_sequences, doc.actors, doc.costumes, room)
        for code in native.split("} override {", 1):
            self.assertIn("drawObjectAt(Door,52,14);", code)
            self.assertRegex(code, r"setObjectState\(Door,0\);\n\s*drawObjectAt\(Door,52,14\);")
            self.assertLess(code.index("drawObjectAt(Door,52,14);"),
                            code.rindex("setObjectState(Door,2);"))
            self.assertNotIn("drawObjectAt(Door,50,13);", code)
        earlier_state_only = modify_sequence_step(raw, identity, 2, "Entfernen")
        parsed = parse_document(earlier_state_only)
        native = inject_interaction_sequences(scummc_room_source(room), room.name,
            parsed.interaction_sequences, parsed.actors, parsed.costumes, room)
        self.assertIn("setObjectState(Door,1);", native.split("} override {", 1)[1])
        removed = modify_sequence_step(earlier_state_only, identity, 1, "Entfernen")
        self.assertEqual(len(sequence_steps(removed, identity)), 1)
        for target, x, y in (("Door", 417, 112), ("Door", 416, 113),
                             ("Door", -8, 112), ("Door", 632, 112),
                             ("Door", 416, 192), ("Key", 400, 104),
                             ("Stairs", 400, 104), ("Missing", 400, 104)):
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Harbor", "Key", "Close",
                    "Objekt versetzen", None, None, target, None, x, y)

    def test_actor_talk_presentation_author_edit_remove_and_export(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            actor = ACTOR_IDS[0]
            identity = "Cellar|R06TransferReturn|Open"
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                "Actor Sprechfarbe", actor, None, None, 42)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                "Actor Sprechtext-Position", actor, None, None, None, -8, -32)
            raw = replace_sequence_step(raw, identity, 0, "Actor Sprechfarbe",
                actor, None, None, 21)
            raw = set_sequence_skippable(raw, identity, True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            self.assertEqual(sequence_step_fields(raw, identity, 0)[:5],
                ("Actor Sprechfarbe", actor, None, None, 21))
            self.assertEqual(sequence_step_fields(raw, identity, 1)[5:7], (-8, -32))
            room = next(r for r in doc.rooms if r.name == "Cellar")
            seq = next(s for s in doc.interaction_sequences
                       if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (seq,), doc.actors, doc.costumes, room)
            for code in native.split("} override {", 1):
                self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", code)
                self.assertIn("setActorTalkColor(21);", code)
                self.assertIn("setActorTalkPos(-8,-32);", code)
                self.assertNotIn("setActorTalkColor(42);", code)
            removed = modify_sequence_step(raw, identity, 1, "Entfernen")
            self.assertEqual(len(sequence_steps(removed, identity)), 1)
            for invalid_actor, color in ((ACTOR_IDS[1], 21), (actor, -1), (actor, 256), (actor, 2.5)):
                with self.assertRaises(ValueError):
                    append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                        "Actor Sprechfarbe", invalid_actor, None, None, color)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                    "Actor Sprechtext-Position", actor, None, None, None, 32768, 0)

    def test_transferred_actor_facing_uses_native_room_presence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor drehen", ACTOR_IDS[0], None, None, None, direction="W")
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(r for r in doc.rooms if r.name == "Cellar")
            sequence = next(s for s in doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (sequence,), doc.actors, doc.costumes, room)
            normal, override = native.split("} override {", 1)
            actor = ACTOR_IDS[0]
            for code in (normal, override):
                self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM)", code)
                self.assertIn("setActorDirection(270);", code)
                self.assertIn("setCurrentActor(VAR_EGO);", code)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor drehen", ACTOR_IDS[1], None, None, None, direction="W")
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor drehen", actor, None, None, None, direction="NW")

    def test_transferred_actor_animation_uses_native_room_presence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor animieren", ACTOR_IDS[0], "gesture", None, None)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(r for r in doc.rooms if r.name == "Cellar")
            sequence = next(s for s in doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (sequence,), doc.actors, doc.costumes, room)
            actor = ACTOR_IDS[0]
            self.assertIn(f"if (getActorRoom({actor}) == VAR_ROOM) {{\n"
                          f"                animateActor({actor},24);", native)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor animieren", ACTOR_IDS[1], "gesture", None, None)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor animieren", actor, "MissingAnimation", None, None)

    def test_transferred_actor_walk_and_wait_use_native_room_presence(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor laufen lassen", ACTOR_IDS[0], None, None, None, 240, 85)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Auf Actor warten", ACTOR_IDS[0], None, None, None)
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(r for r in doc.rooms if r.name == "Cellar")
            sequence = next(s for s in doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (sequence,), doc.actors, doc.costumes, room)
            normal, override = native.split("} override {", 1)
            actor = ACTOR_IDS[0]
            guard = f"if (getActorRoom({actor}) == VAR_ROOM)"
            self.assertEqual(normal.count(guard), 2)
            self.assertIn(f"walkActorTo({actor}, 240, 85);", normal)
            self.assertIn(f"waitForActor({actor});", normal)
            self.assertEqual(override.count(guard), 1)
            self.assertIn(f"putActorAt({actor}, 240, 85, Cellar);", override)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor laufen lassen", ACTOR_IDS[1], None, None, None, 240, 85)

    def test_transferred_actor_restores_authored_room_profile_in_native_interaction(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = author_transfer_project(root, "masked")
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor Z-Clipping", ACTOR_IDS[0], None, None, -1)
            raw = author_transfer_project(root, "masked", profiles=True)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor Z-Clipping", ACTOR_IDS[0], None, None, 0)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Warten", None, None, None, 2)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor Z-Clipping", ACTOR_IDS[0], None, None, -1)
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(room for room in doc.rooms if room.name == "Cellar")
            sequence = next(s for s in doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (sequence,), doc.actors, doc.costumes, room)
            normal, override = native.split("} override {", 1)
            self.assertLess(normal.index("setActorZClip(0);"), normal.index("setActorZClip(1);"))
            self.assertIn("setActorZClip(1);", override)
            self.assertNotIn("setActorZClip(-1);", native)
            guard = f"if (getActorRoom({ACTOR_IDS[0]}) == VAR_ROOM)"
            self.assertEqual(normal.count(guard), 2)
            self.assertEqual(override.count(guard), 1)
            for operator in ("+", "-"):
                redraw = f"setActorElevation(getActorElevation({ACTOR_IDS[0]}) {operator} 1);"
                self.assertEqual(normal.count(redraw), 2)
                self.assertEqual(override.count(redraw), 1)

    def test_restore_profile_probe_rearms_native_start_marker(self):
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_project import ObjectStateStep, DelayStep
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked", restore_profile=True)
            doc = parse_document(raw)
            sequences = {seq.hotspot_id: seq for seq in doc.interaction_sequences
                         if seq.room == "Cellar" and seq.verb == "Close"}
            self.assertEqual(sequences["R06Reveal"].steps[-1], ObjectStateStep("R06Restore", 1))
            self.assertEqual(sequences["R06Restore"].steps[0], ObjectStateStep("R06Restore", 0))
            self.assertEqual(sequences["R06Restore"].steps[1], DelayStep(12))

    def test_transferred_actor_zclip_requires_native_presence_in_both_paths(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_actor_zclip_transfer_probe import author_transfer_project
        from adventure_studio.scumm_two_actor_four_mask_probe import ACTOR_IDS
        with tempfile.TemporaryDirectory() as directory:
            raw = author_transfer_project(Path(directory), "masked")
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor Z-Clipping", ACTOR_IDS[0], None, None, 0)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Warten", None, None, None, 2)
            raw = append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                       "Actor Z-Clipping", ACTOR_IDS[0], None, None, 1)
            raw = set_sequence_skippable(raw, "Cellar|R06TransferReturn|Open", True)
            doc = parse_document(raw)
            self.assertEqual(canonical_json(doc), raw)
            room = next(room for room in doc.rooms if room.name == "Cellar")
            sequence = next(s for s in doc.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Cellar", "R06TransferReturn", "Open"))
            native = inject_interaction_sequences(scummc_room_source(room), "Cellar",
                                                   (sequence,), doc.actors, doc.costumes, room)
            normal, override = native.split("} override {", 1)
            guard = f"if (getActorRoom({ACTOR_IDS[0]}) == VAR_ROOM)"
            self.assertEqual(normal.count(guard), 2)
            self.assertEqual(override.count(guard), 1)
            for operator in ("+", "-"):
                redraw = f"setActorElevation(getActorElevation({ACTOR_IDS[0]}) {operator} 1);"
                self.assertEqual(normal.count(redraw), 2)
                self.assertEqual(override.count(redraw), 1)
            self.assertIn("setActorZClip(1);", override)
            self.assertNotIn("setActorZClip(0);", override)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor Z-Clipping", ACTOR_IDS[1], None, None, 0)
            with self.assertRaises(ValueError):
                append_sequence_step(raw, "Cellar", "R06TransferReturn", "Open",
                                     "Actor Z-Clipping", ACTOR_IDS[0], None, None, 5)

    def test_actor_zclip_roundtrip_native_export_and_escape(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import ZPlane, scummc_room_source
        from adventure_studio.scumm_project import ActorZClipStep
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        room = scrolling_fixture()
        width, height = room.geometry.room_width, room.geometry.room_height
        room = replace(room, zplanes=(ZPlane(1, bytes(
            int(x == 400 and y == 100)
            for y in range(height) for x in range(width))),))
        document = GameDocument("ClipProject", (room, destination_fixture()),
                                (gesture_fixture(),),
                                (ActorAsset("Guide", "NativeGesture", "Harbor", 400, 110),))
        raw = canonical_json(document)
        identity = "Harbor|Key|Close"
        for kind, actor, amount in (("Actor Z-Clipping", "Guide", 1),
                                    ("Warten", None, 2),
                                    ("Actor Z-Clipping", "Guide", 0)):
            raw = append_sequence_step(raw, "Harbor", "Key", "Close",
                                       kind, actor, None, None, amount)
        raw = set_sequence_skippable(raw, identity, True)
        parsed = parse_document(raw)
        self.assertEqual(canonical_json(parsed), raw)
        self.assertEqual(parsed.interaction_sequences[0].steps[0], ActorZClipStep("Guide", 1))
        self.assertEqual(parsed.interaction_sequences[0].steps[2], ActorZClipStep("Guide", 0))
        self.assertEqual(sequence_step_fields(raw, identity, 0)[:5],
                         ("Actor Z-Clipping", "Guide", None, None, 1))
        native = inject_interaction_sequences(scummc_room_source(parsed.rooms[0]), "Harbor",
                                               parsed.interaction_sequences, parsed.actors,
                                               parsed.costumes, parsed.rooms[0])
        normal, override = native.split("} override {", 1)
        self.assertLess(normal.index("setActorZClip(1);"), normal.index("setActorZClip(0);"))
        self.assertIn("setCurrentActor(Guide);", normal)
        self.assertIn("setCurrentActor(VAR_EGO);", normal)
        self.assertIn("setActorZClip(0);", override)
        self.assertNotIn("setActorZClip(1);", override)
        restored = replace_sequence_step(raw, identity, 2, "Actor Z-Clipping",
                                         "Guide", None, None, -1)
        restored_doc = parse_document(restored)
        restored_native = inject_interaction_sequences(scummc_room_source(restored_doc.rooms[0]), "Harbor",
                                                         restored_doc.interaction_sequences, restored_doc.actors,
                                                         restored_doc.costumes, restored_doc.rooms[0])
        self.assertIn("setActorZClip(0);", restored_native.split("} override {", 1)[1])
        self.assertNotIn("setActorZClip(-1);", restored_native)
        for plane in (-2, 2, 5, 1.5, True):
            with self.assertRaises(ValueError):
                replace_sequence_step(raw, identity, 0, "Actor Z-Clipping",
                                      "Guide", None, None, plane)
        with self.assertRaises(ValueError):
            replace_sequence_step(raw, identity, 0, "Actor Z-Clipping",
                                  "Missing", None, None, 1)

    def test_story_linked_export_retains_authored_room_zplane(self):
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        room = scrolling_fixture()
        width, height = room.geometry.room_width, room.geometry.room_height
        from dataclasses import replace
        from adventure_studio.scumm_assets import ZPlane
        masked = replace(room, zplanes=(ZPlane(1, bytes(
            1 if x == 30 and y == 40 else 0
            for y in range(height) for x in range(width))),))
        native = canonical_json(GameDocument("linked_mask", (masked, destination_fixture())))
        combined = parse_document(compose_story_project(story, native))
        harbor = next(room for room in combined.rooms if room.name == "Harbor")
        self.assertEqual(harbor.zplanes, masked.zplanes)

    def test_spoken_line_language_variants_and_escape_stop_all_sounds(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import SoundAsset, VoiceVariant
        from adventure_studio.localization import LanguageCatalog, LocalizedLine, charset_plan
        from adventure_studio.scumm_assets import scummc_room_source
        document = GameDocument("Languages", (scrolling_fixture(), destination_fixture()),
                                sound_assets=(SoundAsset("EnglishVoice", "Harbor", original_voc_effect()),
                                              SoundAsset("GermanVoice", "Harbor", original_voc_effect(330))))
        raw = append_sequence_step(canonical_json(document), "Harbor", "Key", "Close",
                                   "Gesprochene Zeile", None, None, "EnglishVoice", None,
                                   subtitle="I hear a bell.")
        raw = edit_voice_variant(raw, "Harbor|Key|Close", 0, "de", "GermanVoice",
                                 "Ich höre eine Glocke.")
        raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
        parsed = parse_document(raw)
        voice = parsed.interaction_sequences[0].steps[0]
        self.assertEqual(voice.variants, (VoiceVariant("de", "GermanVoice",
                                                       "Ich höre eine Glocke."),))
        self.assertEqual(canonical_json(parsed), raw)
        revised = replace_sequence_step(raw, "Harbor|Key|Close", 0, "Gesprochene Zeile",
                                        None, None, "EnglishVoice", None,
                                        subtitle="A different bell.")
        self.assertEqual(parse_document(revised).interaction_sequences[0].steps[0].variants,
                         voice.variants)
        plan = charset_plan(LanguageCatalog("en", ("de", "en"), (
            LocalizedLine("voice", (("de", "Ich höre eine Glocke."),
                                     ("en", "I hear a bell."))),)))
        native = inject_interaction_sequences(scummc_room_source(parsed.rooms[0]), "Harbor",
                                              parsed.interaction_sequences, (), (), parsed.rooms[0],
                                              parsed.sound_assets, plan)
        self.assertIn("if(GameLanguage == 25701)", native)
        self.assertIn(r'egoSay("Ich h\x80re eine Glocke.");', native)
        self.assertIn('egoSay("I hear a bell.");', native)
        self.assertEqual(native.count("stopSound(EnglishVoice);"), 2)
        self.assertEqual(native.count("stopSound(GermanVoice);"), 2)
        with self.assertRaisesRegex(ValueError, "unique language"):
            edit_voice_variant(raw, "Harbor|Key|Close", 0, "en", "GermanVoice", "Hello")
        with self.assertRaisesRegex(ValueError, "room VOC"):
            edit_voice_variant(raw, "Harbor|Key|Close", 0, "fr", "Unknown", "Bonjour")
        removed = edit_voice_variant(raw, "Harbor|Key|Close", 0, "de", None, None, True)
        self.assertEqual(parse_document(removed).interaction_sequences[0].steps[0].variants, ())
        other_default = set_default_voice_language(removed, "de")
        self.assertEqual(parse_document(other_default).default_voice_language, "de")
        self.assertEqual(canonical_json(parse_document(other_default)), other_default)

    def test_spoken_voc_line_binds_subtitle_and_stops_on_escape(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import SoundAsset, VoiceLineStep, export_document
        document = GameDocument("VoiceProject", (scrolling_fixture(), destination_fixture()),
                                sound_assets=(SoundAsset("Greeting", "Harbor", original_voc_effect()),))
        raw = append_sequence_step(canonical_json(document), "Harbor", "Key", "Close",
                                   "Gesprochene Zeile", None, None, "Greeting", None,
                                   subtitle="The door is open.")
        raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
        parsed = parse_document(raw)
        self.assertEqual(parsed.interaction_sequences[0].steps,
                         (VoiceLineStep("Greeting", "The door is open."),))
        self.assertEqual(canonical_json(parsed), raw)
        self.assertEqual(sequence_step_fields(raw, "Harbor|Key|Close", 0)[8],
                         "The door is open.")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            export_document(parsed, root)
            native = inject_interaction_sequences((root / "Harbor.scc").read_text(),
                                                  "Harbor", parsed.interaction_sequences,
                                                  (), (), parsed.rooms[0], parsed.sound_assets)
            self.assertIn('egoSay("The door is open.");', native)
            self.assertIn("waitForMessage();", native)
            self.assertEqual(native.count("startSound(Greeting);"), 1)
            self.assertEqual(native.count("stopSound(Greeting);"), 2)
        with self.assertRaisesRegex(ValueError, "safe subtitle"):
            append_sequence_step(raw, "Harbor", "Key", "Open", "Gesprochene Zeile",
                                 None, None, "Greeting", None, subtitle='Say "hello"')
        with self.assertRaisesRegex(ValueError, "room VOC"):
            append_sequence_step(raw, "Cellar", "Stairs", "Close", "Gesprochene Zeile",
                                 None, None, "Greeting", None, subtitle="Hello")

    def test_german_voice_subtitle_uses_verified_charset_plan(self):
        from adventure_studio.localization import (LanguageCatalog, LocalizedLine, charset_plan)
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import SoundAsset
        document = GameDocument("GermanVoice", (scrolling_fixture(), destination_fixture()),
                                sound_assets=(SoundAsset("Greeting", "Harbor", original_voc_effect()),))
        raw = append_sequence_step(canonical_json(document), "Harbor", "Key", "Close",
                                   "Gesprochene Zeile", None, None, "Greeting", None,
                                   subtitle="Ich höre die Glocke.")
        parsed = parse_document(raw)
        self.assertEqual(canonical_json(parsed), raw)
        catalog = LanguageCatalog("en", ("en",),
                                  (LocalizedLine("voice_glyphs", (("en", "ö"),)),))
        from adventure_studio.scumm_assets import scummc_room_source
        source = scummc_room_source(parsed.rooms[0])
        native = inject_interaction_sequences(source, "Harbor", parsed.interaction_sequences,
                                              (), (), parsed.rooms[0], parsed.sound_assets,
                                              charset_plan(catalog))
        self.assertIn(r'egoSay("Ich h\x80re die Glocke.");', native)

    def test_voc_sound_effects_reference_room_assets_and_skip_last_state(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import export_document
        document = GameDocument("VocProject", (scrolling_fixture(), destination_fixture()))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            voc = original_voc_effect()
            (root / "effect.voc").write_bytes(voc)
            raw = canonical_json(document)
            raw = import_room_sound(raw, "Harbor", "BellSound", str(root / "effect.voc"))
            raw = import_room_sound(raw, "Harbor", "WindSound", str(root / "effect.voc"))
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Sound starten",
                                       None, None, "BellSound", None)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Sound starten",
                                       None, None, "WindSound", None)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                       None, None, None, 2)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Sound stoppen",
                                       None, None, "BellSound", None)
            raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
            self.assertEqual(canonical_json(parse_document(raw)), raw)
            self.assertEqual(parse_document(raw).sound_assets[0].voc, voc)
            export_document(parse_document(raw), root / "resources")
            self.assertEqual((root / "resources" / "BellSound.voc").read_bytes(), voc)
            source = (root / "resources" / "Harbor.scc").read_text(encoding="utf-8")
            native = inject_interaction_sequences(source, "Harbor",
                                                  parse_document(raw).interaction_sequences,
                                                  (), (), parse_document(raw).rooms[0],
                                                  parse_document(raw).sound_assets)
            self.assertIn('sound BellSound = "BellSound.soun";', native)
            self.assertIn('sound WindSound = "WindSound.soun";', native)
            self.assertLess(native.index('image = "Harbor.bmp";'),
                            native.index('sound BellSound = "BellSound.soun";'))
            self.assertLess(native.index('sound BellSound = "BellSound.soun";'),
                            native.index('object Key {'))
            self.assertEqual(native.count("startSound(BellSound);"), 1)
            self.assertEqual(native.count("stopSound(BellSound);"), 2)
            self.assertEqual(native.count("startSound(WindSound);"), 2)
            fake_upstream(root / "scummc")
            soun = root / "scummc" / "soun"
            soun.write_text("fake executable", encoding="utf-8")
            soun.chmod(0o755)
            calls = []

            def fake_runner(args, **_kwargs):
                calls.append(args)
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"SOUN" if args[0].endswith("/soun") else b"compiled")

            export_native_project(raw, root / "scummc", root / "sounds.zip", fake_runner)
            self.assertEqual(sum("-voc" in args for args in calls), 2)
            with self.assertRaisesRegex(ValueError, "requires a room sound"):
                append_sequence_step(raw, "Cellar", "Stairs", "Close", "Sound starten",
                                     None, None, "BellSound", None)
            with self.assertRaisesRegex(ValueError, "Sound-ID existiert"):
                import_room_sound(raw, "Cellar", "BellSound", str(root / "effect.voc"))
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            self.assertEqual(composed.sound_assets, parse_document(raw).sound_assets)

    def test_imported_midi_controls_skippable_music_cue_and_survives_story_composition(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import export_document
        document = GameDocument("MusicProject", (scrolling_fixture(), destination_fixture()))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            midi = original_midi_theme()
            (root / "theme.mid").write_bytes(midi)
            raw = import_room_music(canonical_json(document), "Harbor", "HarborTheme",
                                    str(root / "theme.mid"))
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Musik stoppen",
                                       None, None, None, None)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                       None, None, None, 2)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Musik starten",
                                       None, None, None, None)
            identity = "Harbor|Key|Close"
            raw = set_sequence_skippable(raw, identity, True)
            self.assertEqual(canonical_json(parse_document(raw)), raw)
            self.assertEqual(parse_document(raw).music_assets[0].midi, midi)
            export_document(parse_document(raw), root / "resources")
            self.assertEqual((root / "resources" / "HarborTheme.mid").read_bytes(), midi)
            source = (root / "resources" / "Harbor.scc").read_text(encoding="utf-8")
            native = inject_interaction_sequences(source, "Harbor",
                                                  parse_document(raw).interaction_sequences,
                                                  (), (), parse_document(raw).rooms[0])
            self.assertIn("stopMusic();", native)
            self.assertEqual(native.count("startMusic(HarborTheme);"), 3)  # room entry, normal, skip
            self.assertIn("if(VAR_OVERRIDE)", native)
            with self.assertRaisesRegex(ValueError, "requires music"):
                append_sequence_step(canonical_json(document), "Harbor", "Key", "Close",
                                     "Musik starten", None, None, None, None)
            with self.assertRaisesRegex(ValueError, "Musik-ID existiert"):
                import_room_music(raw, "Cellar", "HarborTheme", str(root / "theme.mid"))
            with self.assertRaisesRegex(ValueError, "conflicts with hotspot"):
                import_room_music(canonical_json(document), "Harbor", "Key",
                                  str(root / "theme.mid"))
            fake_upstream(root / "scummc")
            executable = root / "scummc" / "soun"
            executable.write_text("fake executable", encoding="utf-8")
            executable.chmod(0o755)
            calls = []

            def fake_runner(args, **_kwargs):
                calls.append(args)
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"SOUN" if args[0].endswith("/soun") else b"compiled")

            archive = export_native_project(raw, root / "scummc", root / "music.zip",
                                            fake_runner)
            self.assertTrue(archive.is_file())
            self.assertEqual(sum(args[0].endswith("/soun") for args in calls), 1)
            self.assertTrue(any("-gmd" in args for args in calls))
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            self.assertEqual(composed.rooms[0].music_id, "HarborTheme")
            self.assertEqual(composed.music_assets[0].midi, midi)

    def test_terminal_room_transition_survives_json_editor_and_native_export(self):
        document = GameDocument("RoomChange", (scrolling_fixture(), destination_fixture()))
        raw = canonical_json(document)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                   None, None, None, 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Gegenstand aufnehmen",
                                   None, None, "Key", None)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Raum wechseln",
                                   None, None, "Cellar", None)
        identity = "Harbor|Key|Close"
        self.assertEqual(sequence_steps(raw, identity)[-1], "Raumwechsel: Cellar")
        self.assertEqual(sequence_step_fields(raw, identity, 2)[3], "Cellar")
        self.assertEqual(canonical_json(parse_document(raw)), raw)
        from adventure_studio.studio_sequences import set_sequence_skippable
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        source = ('    object Key {\n        verb(int vrb, int objA, int objB) {\n'
                  '        }\n    }\n    local script entry() {\n    }\n')
        for skippable in (False, True):
            authored = set_sequence_skippable(raw, identity, skippable)
            result = inject_interaction_sequences(source, "Harbor",
                                                  parse_document(authored).interaction_sequences,
                                                  (), (), document.rooms[0])
            self.assertEqual(result.count("startRoom(Cellar);"), 1)
            self.assertLess(result.index("delaySeconds(2);"), result.index("startRoom(Cellar);"))
            self.assertLess(result.rindex("pickupObject(Key,VAR_ROOM);"),
                            result.index("startRoom(Cellar);"))
            if skippable:
                self.assertLess(result.index("} override {"), result.index("startRoom(Cellar);"))
                self.assertLess(result.index("if(VAR_OVERRIDE)"), result.index("startRoom(Cellar);"))
        with self.assertRaisesRegex(ValueError, "final step"):
            append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                 None, None, None, 1)
        with self.assertRaisesRegex(ValueError, "destination room"):
            replace_sequence_step(raw, identity, 2, "Raum wechseln", None, None,
                                  "Unknown", None)
        with self.assertRaisesRegex(ValueError, "final step"):
            modify_sequence_step(raw, identity, 2, "Nach oben")

    def test_edit_existing_step_in_place_without_changing_trigger_or_order(self):
        document = GameDocument("EditorProject", (scrolling_fixture(), destination_fixture()),
                                (gesture_fixture(),),
                                (ActorAsset("Guide", "NativeGesture", "Harbor", 400, 110),))
        raw = canonical_json(document)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                   None, None, None, 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Auf Actor warten",
                                   "Guide", None, None, None)
        identity = "Harbor|Key|Close"
        self.assertEqual(sequence_step_fields(raw, identity, 0)[4], 2)
        raw = replace_sequence_step(raw, identity, 0, "Actor laufen lassen", "Guide",
                                    None, None, None, 450, 112)
        self.assertEqual(sequence_step_fields(raw, identity, 0)[:2],
                         ("Actor laufen lassen", "Guide"))
        self.assertEqual(sequence_step_fields(raw, identity, 0)[5:7], (450, 112))
        self.assertEqual(sequence_steps(raw, identity),
                         ("Actor Guide: zu (450, 112) laufen lassen", "Auf Actor Guide warten"))
        self.assertEqual(len(parse_document(raw).interaction_sequences), 1)
        raw = set_sequence_condition(raw, identity, "Door", 1)
        guarded_identity = identity + "|Door|1"
        self.assertEqual(sequence_condition_fields(raw, guarded_identity), ("Door", 1))
        raw = duplicate_sequence_variant(raw, guarded_identity, "Door", 2)
        variant_identity = identity + "|Door|2"
        raw = replace_sequence_step(raw, variant_identity, 0, "Warten", None, None, None, 1)
        raw = append_selected_sequence_step(raw, variant_identity, "Gegenstand aufnehmen",
                                            None, None, "Key", None)
        self.assertEqual(sequence_steps(raw, variant_identity)[0], "Warten: 1 s")
        self.assertEqual(sequence_steps(raw, variant_identity)[-1], "Inventar: Key aufnehmen")
        self.assertEqual(len(sequence_choices(raw)), 2)
        with self.assertRaisesRegex(ValueError, "distinct states"):
            duplicate_sequence_variant(raw, guarded_identity, "Door", 2)
        raw = set_sequence_condition(raw, guarded_identity, None, 0)
        self.assertEqual(sequence_condition_fields(raw, identity), (None, 0))
        with self.assertRaisesRegex(ValueError, "Schritt existiert nicht"):
            replace_sequence_step(raw, identity, 3, "Warten", None, None, None, 2)

    def test_author_reorder_and_remove_native_actions_in_project_json(self):
        document = GameDocument("EditorProject", (scrolling_fixture(), destination_fixture()),
                                (gesture_fixture(),),
                                (ActorAsset("Guide", "NativeGesture", "Harbor", 400, 110),))
        raw = canonical_json(document)
        rooms, objects, actors = project_choices(raw, "Harbor")
        self.assertIn("Harbor", rooms)
        self.assertIn("Key", objects)
        self.assertIn("Guide", actors)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor animieren", "Guide",
                                   "gesture", None, None)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Objektzustand setzen",
                                   None, None, "Door", 2)
        identity = "Harbor|Key|Close"
        self.assertEqual(len(sequence_choices(raw)), 1)
        self.assertEqual(len(sequence_steps(raw, identity)), 3)
        raw = modify_sequence_step(raw, identity, 2, "Nach oben")
        steps = parse_document(raw).interaction_sequences[0].steps
        self.assertEqual(steps[1].hotspot_id, "Door")
        raw = modify_sequence_step(raw, identity, 2, "Entfernen")
        self.assertEqual(len(parse_document(raw).interaction_sequences[0].steps), 2)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor versetzen", "Guide",
                                   None, None, None, 420, 112)
        self.assertEqual(sequence_steps(raw, identity)[-1], "Actor Guide: zu (420, 112) setzen")
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor laufen lassen", "Guide",
                                   None, None, None, 450, 112)
        self.assertEqual(sequence_steps(raw, identity)[-1], "Actor Guide: zu (450, 112) laufen lassen")
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Auf Actor warten", "Guide",
                                   None, None, None)
        self.assertEqual(sequence_steps(raw, identity)[-1], "Auf Actor Guide warten")
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor drehen", "Guide",
                                   None, None, None, direction="N")
        self.assertEqual(sequence_steps(raw, identity)[-1], "Actor Guide: Richtung N")
        with self.assertRaisesRegex(ValueError, "vorhandenes Objekt und einen gültigen Bildzustand"):
            append_sequence_step(raw, "Harbor", "Key", "Pull", "Objektzustand setzen",
                                 None, None, "MissingObject", 2)

        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        combined = parse_document(compose_story_project(story, raw))
        self.assertEqual(combined.actors, document.actors)
        self.assertEqual(combined.interaction_sequences, parse_document(raw).interaction_sequences)
        self.assertEqual(len(combined.rooms), 3)
        self.assertTrue(combined.rooms[0].use_rules)
        with self.assertRaisesRegex(ValueError, "Interaction sequence requires an existing room hotspot"):
            compose_story_project(story.replace('"Key"', '"NewKey"'), raw)

        studio_file = canonical_studio_project(story, raw)
        restored_story, restored_native = parse_studio_project(studio_file)
        self.assertEqual(restored_story, canonical_story_json(parse_story_document(story)))
        self.assertEqual(parse_document(restored_native).interaction_sequences,
                         parse_document(raw).interaction_sequences)
        restored_native = append_sequence_step(restored_native, "Harbor", "Key", "Close",
                                               "Warten", None, None, None, 3)
        saved_again = canonical_studio_project(restored_story, restored_native)
        self.assertEqual(len(parse_document(parse_studio_project(saved_again)[1])
                             .interaction_sequences[0].steps), 7)
        self.assertEqual(canonical_studio_project(*parse_studio_project(saved_again)), saved_again)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            if importlib.util.find_spec("PIL") is None:
                return  # The Studio CI runs this PNG path with its optional Pillow dependency.
            from PIL import Image
            sprite = root / "hero.png"
            image = Image.new("RGBA", (8, 12), (0, 0, 0, 0))
            for x in range(2, 6):
                for y in range(2, 11):
                    image.putpixel((x, y), (40, 130, 220, 255))
            image.save(sprite)
            raw = create_costume(raw, str(sprite), "PixelCostume")
            raw = add_actor(raw, "PixelHero", "PixelCostume", "Harbor", 220, 100, "S", "Pixel Hero")
            raw = move_actor(raw, "PixelHero", "Harbor", 240, 106, "E")
            second = root / "hero-wave.png"
            wave = Image.new("RGBA", (8, 12), (0, 0, 0, 0))
            for x in range(1, 7):
                for y in range(1, 9):
                    wave.putpixel((x, y), (40, 130, 220, 255) if x < 4 else (220, 60, 80, 255))
            wave.save(second)
            raw = add_costume_frame(raw, "PixelCostume", str(second), "Pose1")
            self.assertEqual(costume_frame_names(raw, "PixelCostume"), ("Pose0", "Pose1"))
            with self.assertRaisesRegex(ValueError, "vorhandenes Costume-Frame"):
                set_costume_speaking_pose(raw, "PixelCostume", "NotImported")
            raw = set_costume_speaking_pose(raw, "PixelCostume", "Pose1")
            speaking = next(animation for animation in parse_document(raw).costumes[-1].animations
                            if animation.name == "gesture")
            self.assertEqual(speaking.index, 24)
            self.assertEqual({direction.direction for direction in speaking.directions},
                             {"N", "E", "S", "W"})
            self.assertTrue(all(direction.commands == ("Pose1",) and direction.loop
                                for direction in speaking.directions))
            raw = set_costume_animation(raw, "PixelCostume", "wave", 28, "E",
                                        "Pose0, COUNT, Pose1", False)
            raw = set_actor_initial_animation(raw, "PixelHero", "wave")
            self.assertEqual(parse_document(raw).actors[-1].initial_animation, "wave")
            gallery = costume_timeline_images(raw, "PixelCostume", "wave", "E")
            self.assertEqual([label for _, label in gallery],
                             ["1. Pose0", "2. COUNT", "3. Pose1"])
            self.assertEqual(gallery[0][0].size, (112, 112))
            raw = edit_costume_timeline(raw, "PixelCostume", "wave", "E", 2, "Nach oben")
            raw = edit_costume_timeline(raw, "PixelCostume", "wave", "E", None,
                                        "Anhängen", "Pose0")
            preview = render_costume_preview(raw, "PixelCostume", "wave", "E", 180,
                                             root / "wave-preview.gif")
            with Image.open(preview) as animation_preview:
                self.assertEqual(animation_preview.format, "GIF")
                self.assertEqual(animation_preview.n_frames, 3)
                self.assertEqual(animation_preview.info["duration"], 180)
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Actor animieren",
                                       "PixelHero", "wave", None, None)
            created = parse_document(raw)
            self.assertEqual((created.actors[-1].x, created.actors[-1].direction), (240, "E"))
            self.assertEqual(created.costumes[-1].frames[0].pixels.count(1), 36)
            self.assertEqual(len(created.costumes[-1].frames), 2)
            self.assertEqual(created.costumes[-1].animations[-1].directions[0].commands,
                             ("Pose0", "Pose1", "COUNT", "Pose0"))
            self.assertEqual(created.costumes[-1].animations[-1].index, 28)
            fake_upstream(root / "scummc")
            road = root / "scummc" / "examples" / "road"
            source = road / "common.scc"
            source.write_text(source.read_text(encoding="utf-8").replace(
                "room ResRoom {\n", 'room ResRoom {\n    cost egoCost = "devil.cost";\n'
                '    script setupActors() {\n'
                '        // set VAR_EGO so we can use the *Ego* functions\n'
                '    }\n'), encoding="utf-8")
            header = road / "common.sch"
            header.write_text("// define an actor for our hero\nactor hero;\n" +
                              header.read_text(encoding="utf-8"), encoding="utf-8")
            compiler = root / "scummc" / "cost"
            compiler.write_text("fake executable", encoding="utf-8")
            compiler.chmod(0o755)

            def fake_runner(args, **_kwargs):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    if target.name == "Harbor.roobj":
                        source = Path(args[-1]).read_text(encoding="utf-8")
                        self.assertIn("case Close:", source)
                        self.assertLess(source.index("animateActor(Guide,24);"),
                                        source.index("setObjectState(Door,2);"))
                        self.assertIn("animateActor(PixelHero,28);", source)
                    if target.name == "PixelCostume.cost":
                        script = Path(args[-1]).read_text(encoding="utf-8")
                        self.assertIn("anim gesture @ 24", script)
                        self.assertIn("anim wave @ 28", script)
                        self.assertIn("body(Pose0, Pose1, COUNT, Pose0)", script)
                    target.write_bytes(b"COST" if target.suffix == ".cost" else b"compiled")

            result = export_native_project(raw, root / "scummc", root / "game.zip", fake_runner,
                                           story_raw=story)
            with ZipFile(result) as archive:
                restored = parse_document(archive.read("project.json").decode("utf-8"))
                self.assertEqual(restored.interaction_sequences, parse_document(raw).interaction_sequences)
                self.assertEqual(archive.read("story.json").decode("utf-8"),
                                 canonical_story_json(parse_story_document(story)))

    def test_timed_state_rejects_dialogue_speakers_and_answer_objects(self):
        from adventure_studio.dialogue_demo import dialogue_fixture
        import json

        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story.json").read_text(
            encoding="utf-8")
        for choices in (False, True):
            raw = compose_story_project(dialogue_fixture(story, choices=choices))
            document = parse_document(raw)
            room = document.rooms[0]
            targets = ["HarborKeeper"]
            if choices:
                targets.extend(choice.object_id for rule in room.talk_rules
                               for stage in (rule, *rule.stages) for choice in stage.choices)
            for target in targets:
                with self.subTest(choices=choices, target=target):
                    # An unbound dialogue object with IM01 is not a
                    # decoration just because it has no Actor binding.
                    self.assertTrue(next(h for h in room.hotspots if h.id == target).sprite_pixels)
                    with self.assertRaisesRegex(ValueError, "Timed state requires"):
                        append_sequence_step(raw, room.name, target, "Push",
                                             "Objekt-Zeitfenster starten", None, None, target, 12,
                                             x=0, y=1)
                    # Reject the same invalid operation on native JSON load,
                    # not only on the editor's typed serialization path.
                    data = json.loads(raw)
                    data["interaction_sequences"] = [{
                        "room": room.name, "hotspot_id": target, "verb": "Push",
                        "steps": [{"type": "timed_object_state", "hotspot_id": target,
                                   "seconds": 12, "active_state": 0, "expired_state": 1}],
                    }]
                    with self.assertRaisesRegex(ValueError, "Timed state requires"):
                        parse_document(json.dumps(data))

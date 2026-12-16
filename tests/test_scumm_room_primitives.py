"""Native-source compatibility checks for v6 mask and walkbox assets."""

import struct
import tempfile
import unittest
from importlib.util import find_spec
from dataclasses import replace
from pathlib import Path

from adventure_studio.scumm_assets import (ScaleCurve, ZPlane, _native_box_file,
                                          destination_fixture, scrolling_fixture,
                                          scummc_room_source, write_game_sources,
                                          write_room_sources)
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.scumm_room_fixture import native_room, perspective_room
from adventure_studio.studio_sequences import author_room_walkbox, author_room_box_connections, author_room_scale_curve, compose_story_project
from adventure_studio.studio_sequences import import_room_zplane, author_room_walkbox_zplane


class RoomNativePrimitiveTests(unittest.TestCase):
    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_object_zmask_png_json_story_and_native_im01(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("object_mask", (room, destination_fixture())))
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            png = directory / "object-mask.png"
            Image.new("L", (16, 16), color=255).save(png)
            updated = import_object_zplane(raw, "Harbor", "Door", str(png))
            authored = parse_document(updated).rooms[0]
            door = next(h for h in authored.hotspots if h.id == "Door")
            self.assertEqual(door.object_zplane_pixels, bytes([1]) * 256)
            write_room_sources(authored, directory)
            source = (directory / "Harbor.scc").read_text()
            self.assertIn('"Door.bmp", { "DoorZ01.bmp" }', source)
            self.assertTrue((directory / "DoorZ01.bmp").exists())
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, updated))
            saved = next(h for r in composed.rooms if r.name == "Harbor"
                         for h in r.hotspots if h.id == "Door")
            self.assertEqual(saved.object_zplane_pixels, door.object_zplane_pixels)
            Image.new("L", (8, 8), color=255).save(png)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(updated, "Harbor", "Door", str(png))
            with self.assertRaisesRegex(ValueError, "Objektbild"):
                import_object_zplane(raw, "Harbor", "missing", str(png))

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_second_object_state_zmask_roundtrip_and_native_im02(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("two_state_mask", (room, destination_fixture())))
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            png = directory / "door-mask.png"
            Image.new("L", (16, 16), color=255).save(png)
            first = import_object_zplane(raw, "Harbor", "Door", str(png), 1)
            Image.new("L", (16, 16), color=0).save(png)
            second = import_object_zplane(first, "Harbor", "Door", str(png), 2)
            saved = next(h for h in parse_document(second).rooms[0].hotspots if h.id == "Door")
            self.assertEqual(saved.object_zplane_pixels, bytes([1]) * 256)
            self.assertEqual(saved.open_object_zplane_pixels, bytes(256))
            write_room_sources(parse_document(second).rooms[0], directory)
            source = (directory / "Harbor.scc").read_text()
            self.assertIn('"Door.bmp", { "DoorZ01.bmp" }', source)
            self.assertIn('"DoorOpen.bmp", { "DoorOpenZ01.bmp" }', source)
            self.assertTrue((directory / "DoorZ01.bmp").is_file())
            self.assertTrue((directory / "DoorOpenZ01.bmp").is_file())
            story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, second))
            persisted = next(h for r in composed.rooms if r.name == "Harbor"
                             for h in r.hotspots if h.id == "Door")
            self.assertEqual(persisted.open_object_zplane_pixels, saved.open_object_zplane_pixels)
            with self.assertRaisesRegex(ValueError, "vorhandenen Objektbildzustand"):
                import_object_zplane(first, "Harbor", "Key", str(png), 2)
            with self.assertRaisesRegex(ValueError, "vorhandenen Objektbildzustand"):
                import_object_zplane(first, "Harbor", "Door", str(png), 3)
            with self.assertRaisesRegex(ValueError, "vorhandenen Objektbildzustand"):
                import_object_zplane(first, "Harbor", "Door", str(png), 4)
            Image.new("L", (8, 8), color=255).save(png)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(first, "Harbor", "Door", str(png), 2)


    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im01_third_zplane_roundtrip_and_native_scummc(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im01_zp03", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            clear, mask = root / "clear.png", root / "mask.png"
            Image.new("L", (16, 16), 0).save(clear)
            Image.new("L", (16, 16), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "ZP03 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(mask), 1, 3)
            first = import_object_zplane(raw, "Harbor", "Door", str(clear), 1, 1)
            with self.assertRaisesRegex(ValueError, "ZP03 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(first, "Harbor", "Door", str(mask), 1, 3)
            second = import_object_zplane(first, "Harbor", "Door", str(clear), 1, 2)
            with self.assertRaisesRegex(ValueError, "ZP03 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(second, "Harbor", "Door", str(mask), 2, 3)
            final = import_object_zplane(second, "Harbor", "Door", str(mask), 1, 3)
            document = parse_document(final)
            door = next(h for h in document.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(door.object_zplane_pixels, bytes(256))
            self.assertEqual(door.object_zplane2_pixels, bytes(256))
            self.assertEqual(door.object_zplane3_pixels, bytes([1]) * 256)
            self.assertIsNone(door.open_object_zplane2_pixels)
            self.assertEqual(parse_document(canonical_json(document)).rooms[0]
                             .hotspots[1].object_zplane3_pixels, door.object_zplane3_pixels)
            story = (Path(__file__).resolve().parents[1] /
                     "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, final))
            saved = next(h for r in composed.rooms if r.name == "Harbor"
                         for h in r.hotspots if h.id == "Door")
            self.assertEqual(saved.object_zplane3_pixels, bytes([1]) * 256)
            write_room_sources(document.rooms[0], root)
            source = (root / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn('"DoorZ01.bmp", "DoorZ02.bmp", "DoorZ03.bmp"', source)
            self.assertTrue((root / "DoorZ03.bmp").is_file())
            Image.new("L", (8, 8), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(second, "Harbor", "Door", str(mask), 1, 3)
            bad = replace(door, object_zplane3_pixels=bytes([2]) * 256)
            with self.assertRaisesRegex(ValueError, "binary"):
                write_room_sources(replace(document.rooms[0], hotspots=(
                    document.rooms[0].hotspots[0], bad)), root / "invalid")

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im02_third_zplane_roundtrip_story_and_native_scummc(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im02_zp03", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            clear, mask = root / "clear.png", root / "mask.png"
            Image.new("L", (16, 16), 0).save(clear)
            Image.new("L", (16, 16), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "ZP03 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(mask), 2, 3)
            first = import_object_zplane(raw, "Harbor", "Door", str(clear), 1, 1)
            first = import_object_zplane(first, "Harbor", "Door", str(clear), 1, 2)
            first = import_object_zplane(first, "Harbor", "Door", str(mask), 1, 3)
            open_first = import_object_zplane(first, "Harbor", "Door", str(clear), 2, 1)
            with self.assertRaisesRegex(ValueError, "ZP03 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(open_first, "Harbor", "Door", str(mask), 2, 3)
            open_second = import_object_zplane(open_first, "Harbor", "Door", str(clear), 2, 2)
            final = import_object_zplane(open_second, "Harbor", "Door", str(mask), 2, 3)
            doc = parse_document(final)
            door = next(h for h in doc.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(door.open_object_zplane_pixels, bytes(256))
            self.assertEqual(door.open_object_zplane2_pixels, bytes(256))
            self.assertEqual(door.open_object_zplane3_pixels, bytes([1]) * 256)
            self.assertEqual(door.object_zplane3_pixels, bytes([1]) * 256)
            self.assertEqual(parse_document(canonical_json(doc)).rooms[0]
                             .hotspots[1].open_object_zplane3_pixels, bytes([1]) * 256)
            story = (Path(__file__).resolve().parents[1] /
                     "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, final))
            saved = next(h for r in composed.rooms if r.name == "Harbor"
                         for h in r.hotspots if h.id == "Door")
            self.assertEqual(saved.open_object_zplane3_pixels, bytes([1]) * 256)
            self.assertEqual(saved.object_zplane3_pixels, bytes([1]) * 256)
            write_room_sources(doc.rooms[0], root)
            scc = (root / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn('"DoorOpenZ01.bmp", "DoorOpenZ02.bmp", "DoorOpenZ03.bmp"', scc)
            self.assertIn('"DoorZ01.bmp", "DoorZ02.bmp", "DoorZ03.bmp"', scc)
            self.assertTrue((root / "DoorOpenZ03.bmp").is_file())
            self.assertNotIn("open_object_zplane3_pixels", canonical_json(parse_document(open_second)))
            Image.new("L", (8, 8), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(open_second, "Harbor", "Door", str(mask), 2, 3)
            bad = replace(door, open_object_zplane3_pixels=bytes([2]) * 256)
            with self.assertRaisesRegex(ValueError, "binary"):
                write_room_sources(replace(doc.rooms[0], hotspots=(
                    doc.rooms[0].hotspots[0], bad)), root / "invalid")

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im01_fourth_zplane_roundtrip_story_and_native_scummc(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im01_zp04", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            clear, mask = root / "clear.png", root / "mask.png"
            Image.new("L", (16, 16), 0).save(clear)
            Image.new("L", (16, 16), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "ZP04 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(mask), 1, 4)
            first = import_object_zplane(raw, "Harbor", "Door", str(clear), 1, 1)
            first = import_object_zplane(first, "Harbor", "Door", str(clear), 1, 2)
            with self.assertRaisesRegex(ValueError, "ZP04 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(first, "Harbor", "Door", str(mask), 1, 4)
            third = import_object_zplane(first, "Harbor", "Door", str(clear), 1, 3)
            for layer in (1, 2, 3):
                third = import_object_zplane(third, "Harbor", "Door", str(clear), 2, layer)
            self.assertEqual(parse_document(import_object_zplane(
                third, "Harbor", "Door", str(mask), 2, 4)).rooms[0]
                .hotspots[1].open_object_zplane4_pixels, bytes([1]) * 256)
            final = import_object_zplane(third, "Harbor", "Door", str(mask), 1, 4)
            doc = parse_document(final)
            door = next(h for h in doc.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(door.object_zplane4_pixels, bytes([1]) * 256)
            self.assertEqual(door.object_zplane3_pixels, bytes(256))
            self.assertEqual(door.open_object_zplane3_pixels, bytes(256))
            self.assertEqual(parse_document(canonical_json(doc)).rooms[0]
                             .hotspots[1].object_zplane4_pixels, bytes([1]) * 256)
            story = (Path(__file__).resolve().parents[1] /
                     "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, final))
            saved = next(h for room in composed.rooms if room.name == "Harbor"
                         for h in room.hotspots if h.id == "Door")
            self.assertEqual(saved.object_zplane4_pixels, bytes([1]) * 256)
            self.assertEqual(saved.open_object_zplane3_pixels, bytes(256))
            write_room_sources(doc.rooms[0], root)
            scc = (root / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn('"DoorZ01.bmp", "DoorZ02.bmp", "DoorZ03.bmp", "DoorZ04.bmp"', scc)
            self.assertIn('"DoorOpenZ01.bmp", "DoorOpenZ02.bmp", "DoorOpenZ03.bmp"', scc)
            self.assertTrue((root / "DoorZ04.bmp").is_file())
            self.assertNotIn("object_zplane4_pixels", canonical_json(parse_document(third)))
            Image.new("L", (8, 8), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(third, "Harbor", "Door", str(mask), 1, 4)
            bad = replace(door, object_zplane4_pixels=bytes([2]) * 256)
            with self.assertRaisesRegex(ValueError, "binary"):
                write_room_sources(replace(doc.rooms[0], hotspots=(
                    doc.rooms[0].hotspots[0], bad)), root / "invalid")

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im02_fourth_zplane_roundtrip_story_and_native_scummc(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im02_zp04", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            clear, mask = root / "clear.png", root / "mask.png"
            Image.new("L", (16, 16), 0).save(clear)
            Image.new("L", (16, 16), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "ZP04 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(mask), 2, 4)
            first = raw
            for layer in (1, 2, 3, 4):
                first = import_object_zplane(first, "Harbor", "Door", str(clear), 1, layer)
            for layer in (1, 2):
                first = import_object_zplane(first, "Harbor", "Door", str(clear), 2, layer)
            with self.assertRaisesRegex(ValueError, "ZP04 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(first, "Harbor", "Door", str(mask), 2, 4)
            third = import_object_zplane(first, "Harbor", "Door", str(clear), 2, 3)
            final = import_object_zplane(third, "Harbor", "Door", str(mask), 2, 4)
            document = parse_document(final)
            door = next(h for h in document.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(door.open_object_zplane4_pixels, bytes([1]) * 256)
            self.assertEqual(door.object_zplane4_pixels, bytes(256))
            self.assertEqual(door.open_object_zplane3_pixels, bytes(256))
            self.assertEqual(parse_document(canonical_json(document)).rooms[0]
                             .hotspots[1].open_object_zplane4_pixels, bytes([1]) * 256)
            story = (Path(__file__).resolve().parents[1] /
                     "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, final))
            saved = next(h for room in composed.rooms if room.name == "Harbor"
                         for h in room.hotspots if h.id == "Door")
            self.assertEqual(saved.open_object_zplane4_pixels, bytes([1]) * 256)
            self.assertEqual(saved.object_zplane4_pixels, bytes(256))
            write_room_sources(document.rooms[0], root)
            source = (root / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn('"DoorOpenZ01.bmp", "DoorOpenZ02.bmp", "DoorOpenZ03.bmp", "DoorOpenZ04.bmp"', source)
            self.assertIn('"DoorZ01.bmp", "DoorZ02.bmp", "DoorZ03.bmp", "DoorZ04.bmp"', source)
            self.assertTrue((root / "DoorOpenZ04.bmp").is_file())
            self.assertNotIn("open_object_zplane4_pixels", canonical_json(parse_document(third)))
            Image.new("L", (8, 8), 255).save(mask)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(third, "Harbor", "Door", str(mask), 2, 4)
            bad = replace(door, open_object_zplane4_pixels=bytes([2]) * 256)
            with self.assertRaisesRegex(ValueError, "binary"):
                write_room_sources(replace(document.rooms[0], hotspots=(
                    document.rooms[0].hotspots[0], bad)), root / "invalid")

    @unittest.skipUnless(find_spec("PIL"), "Room preview requires optional studio Pillow")
    def test_walkbox_preview_uses_world_geometry_routes_and_selected_mask(self):
        from adventure_studio.studio_sequences import render_room_walkbox_preview

        raw = canonical_json(GameDocument("walkbox_preview",
                                          (native_room(), destination_fixture())))
        image = render_room_walkbox_preview(raw, "Harbor", 2)
        self.assertEqual(image.size, (640, 200))
        self.assertEqual(image.mode, "RGB")
        self.assertEqual(image.getpixel((200, 70)), (255, 190, 60))
        self.assertEqual(image.getpixel((120, 110)), (80, 225, 255))
        self.assertNotEqual(image.getpixel((500, 65)), (240, 175, 95))
        self.assertEqual(image.getpixel((300, 30)), (70, 130, 190))
        unmasked = render_room_walkbox_preview(raw, "Harbor", 1)
        self.assertEqual(unmasked.getpixel((500, 65)), (240, 175, 95))
        self.assertEqual(unmasked.getpixel((20, 70)), (255, 190, 60))
        disconnected = author_room_box_connections(raw, "Harbor", "")
        self.assertNotEqual(render_room_walkbox_preview(disconnected, "Harbor", 2)
                            .getpixel((120, 110)), (80, 225, 255))
        self.assertEqual(render_room_walkbox_preview(raw, "Cellar", 1)
                         .getpixel((20, 70)), (120, 70, 180))
        self.assertEqual(canonical_json(parse_document(raw)), raw)

    @unittest.skipUnless(find_spec("PIL"), "Room preview requires optional studio Pillow")
    def test_walkbox_click_draft_is_editable_and_only_commits_on_authoring(self):
        from adventure_studio.studio_sequences import (
            edit_room_walkbox_draft, render_room_walkbox_preview)

        raw = canonical_json(GameDocument("click_draft",
                                          (scrolling_fixture(), destination_fixture())))
        draft = ""
        for point in ((20, 80), (140, 80), (140, 140), (20, 140)):
            draft = edit_room_walkbox_draft(raw, "Harbor", draft, point)
        self.assertEqual(draft, "20,80; 140,80; 140,140; 20,140")
        image = render_room_walkbox_preview(raw, "Harbor", 1, draft)
        self.assertEqual(image.getpixel((20, 80)), (255, 255, 255))
        self.assertEqual(parse_document(raw).rooms[0].walkboxes, ())
        with self.assertRaises(ValueError):
            edit_room_walkbox_draft(raw, "Harbor", draft, (30, 100))
        draft = edit_room_walkbox_draft(raw, "Harbor", draft, None)
        self.assertEqual(draft, "20,80; 140,80; 140,140")
        for point in ((-1, 0), (640, 100), (20, 80), (1.5, 80)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                edit_room_walkbox_draft(raw, "Harbor", draft, point)
        result = author_room_walkbox(raw, "Harbor", 1, draft)
        self.assertEqual(parse_document(result).rooms[0].walkboxes[0].corners,
                         ((20, 80), (140, 80), (140, 140), (140, 140)))
        self.assertEqual(edit_room_walkbox_draft(raw, "Harbor", "", None), "")

    @unittest.skipUnless(find_spec("PIL"), "Room preview requires optional studio Pillow")
    def test_move_one_walkbox_corner_preserves_geometry_metadata_and_other_boxes(self):
        from adventure_studio.studio_sequences import (
            edit_room_walkbox_draft, room_walkbox_form_values, render_room_walkbox_preview)

        raw = canonical_json(GameDocument("move_corner",
                                          (native_room(), destination_fixture())))
        draft, _ = room_walkbox_form_values(raw, "Harbor", 2)
        moved = edit_room_walkbox_draft(raw, "Harbor", draft, (620, 80), corner=2)
        self.assertEqual(moved, "120,70; 620,80; 639,150; 120,150")
        preview = render_room_walkbox_preview(raw, "Harbor", 2, moved)
        self.assertEqual(preview.getpixel((620, 80)), (255, 255, 255))
        self.assertEqual(room_walkbox_form_values(raw, "Harbor", 2)[0], draft)
        updated = author_room_walkbox(raw, "Harbor", 2, moved)
        before, after = parse_document(raw), parse_document(updated)
        room = before.rooms[0]
        self.assertEqual(after, replace(before, rooms=(
            replace(room, walkboxes=(room.walkboxes[0], replace(
                room.walkboxes[1], corners=((120, 70), (620, 80), (639, 150), (120, 150))))),
            *before.rooms[1:])))
        for corner, point in ((0, (620, 80)), (5, (620, 80)),
                              (True, (620, 80)), (2, (120, 70)),
                              (2, (640, 80)), (2, None)):
            with self.subTest(corner=corner, point=point), self.assertRaises(ValueError):
                edit_room_walkbox_draft(raw, "Harbor", draft, point, corner=corner)
        triangle = "120,70; 639,100; 120,150"
        self.assertEqual(edit_room_walkbox_draft(raw, "Harbor", triangle, (620, 100), corner=2),
                         "120,70; 620,100; 120,150")
        with self.assertRaises(ValueError):
            edit_room_walkbox_draft(raw, "Harbor", triangle, (620, 100), corner=4)
        invalid = edit_room_walkbox_draft(raw, "Harbor", draft, (100, 160), corner=2)
        with self.assertRaises(ValueError):
            author_room_walkbox(raw, "Harbor", 2, invalid)

    @unittest.skipUnless(find_spec("PIL"), "Z-plane preview requires optional studio Pillow")
    def test_room_zplane_paint_draft_is_binary_clipped_and_commits_only_selected_plane(self):
        from adventure_studio.studio_sequences import (
            load_room_zplane_draft, paint_room_zplane_draft,
            render_room_zplane_draft, commit_room_zplane_draft)

        room = native_room()
        room = replace(room, zplanes=room.zplanes + (ZPlane(2, bytes(640 * 200)),))
        raw = canonical_json(GameDocument("mask_draft", (room, destination_fixture())))
        self.assertIsNone(load_room_zplane_draft(raw, "Cellar", 1))
        draft = load_room_zplane_draft(raw, "Harbor", 1)
        painted = paint_room_zplane_draft(raw, draft, (0, 0), 2, True)
        erased = paint_room_zplane_draft(raw, painted, (500, 80), 1, False)
        preview = render_room_zplane_draft(raw, erased)
        self.assertEqual(preview.size, (640, 200))
        self.assertNotEqual(preview.getpixel((0, 0)), (70, 130, 190))
        self.assertEqual(preview.getpixel((500, 80)), (240, 175, 95))
        self.assertEqual(parse_document(raw).rooms[0], room)
        updated = commit_room_zplane_draft(raw, erased)
        result = parse_document(updated)
        expected = bytearray(room.zplanes[0].pixels)
        for y in range(3):
            for x in range(3):
                expected[y * 640 + x] = 1
        for y in range(79, 82):
            for x in range(499, 502):
                expected[y * 640 + x] = 0
        self.assertEqual(result, replace(parse_document(raw), rooms=(
            replace(room, zplanes=(ZPlane(1, bytes(expected)), room.zplanes[1])),
            destination_fixture())))
        self.assertEqual(load_room_zplane_draft(updated, "Harbor", 1)[3], bytes(expected))
        with self.assertRaisesRegex(ValueError, "Entwurf"):
            commit_room_zplane_draft(updated, erased)
        for point, radius, value in (((-1, 0), 0, True), ((640, 1), 0, True),
                                     ((10, 10), 33, True), ((10, 10), 0, 1)):
            with self.subTest(point=point, radius=radius, value=value), self.assertRaises(ValueError):
                paint_room_zplane_draft(raw, draft, point, radius, value)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(result.rooms[0], Path(directory))
            from PIL import Image
            with Image.open(Path(directory) / "HarborZ01.bmp") as mask:
                mask = mask.convert("L")
                self.assertEqual(mask.getpixel((0, 0)), 255)
                self.assertEqual(mask.getpixel((500, 80)), 0)

    @unittest.skipUnless(find_spec("PIL"), "Binary mask verification requires Pillow")
    def test_binary_mask_bmp_is_packed_msb_first_and_bottom_up(self):
        from PIL import Image
        from io import BytesIO
        from adventure_studio.scumm_assets import _binary_mask_bmp

        # Cross a byte and DWORD boundary, with independent rows and padding.
        width, height = 40, 2
        pixels = bytes(int((x, y) in {(0, 0), (7, 0), (8, 0), (39, 0), (16, 1)})
                       for y in range(height) for x in range(width))
        bmp = _binary_mask_bmp(width, height, pixels)
        self.assertEqual(struct.unpack_from("<H", bmp, 28)[0], 1)
        self.assertEqual(struct.unpack_from("<I", bmp, 46)[0], 2)
        offset = struct.unpack_from("<I", bmp, 10)[0]
        self.assertEqual(bmp[54:offset], bytes((0, 0, 0, 0, 255, 255, 255, 0)))
        self.assertEqual(bmp[offset:], bytes((0, 0, 128, 0, 0, 0, 0, 0,
                                             129, 128, 0, 0, 1, 0, 0, 0)))
        with Image.open(BytesIO(bmp)) as mask:
            self.assertEqual(mask.size, (width, height))
            self.assertEqual(mask.convert("L").tobytes(), bytes(p * 255 for p in pixels))

    @unittest.skipUnless(find_spec("PIL"), "Z-plane preview requires optional studio Pillow")
    def test_create_new_room_zplane_without_png_preserves_existing_data(self):
        from adventure_studio.studio_sequences import (
            new_room_zplane_draft, load_room_zplane_draft, paint_room_zplane_draft,
            render_room_zplane_draft, commit_room_zplane_draft)

        room = native_room()
        raw = canonical_json(GameDocument("new_mask_draft", (room, destination_fixture())))
        self.assertIsNone(load_room_zplane_draft(raw, "Harbor", 2))
        draft = new_room_zplane_draft(raw, "Harbor", 2)
        self.assertEqual(draft, ("Harbor", 2, None, bytes(640 * 200)))
        self.assertEqual(render_room_zplane_draft(raw, draft).getpixel((500, 80)),
                         (240, 175, 95))
        painted = paint_room_zplane_draft(raw, draft, (500, 80), 1, True)
        self.assertEqual(parse_document(raw).rooms[0].zplanes, room.zplanes)
        updated = commit_room_zplane_draft(raw, painted)
        expected = bytearray(640 * 200)
        for y in range(79, 82):
            for x in range(499, 502):
                expected[y * 640 + x] = 1
        self.assertEqual(parse_document(updated), replace(parse_document(raw), rooms=(
            replace(room, zplanes=room.zplanes + (ZPlane(2, bytes(expected)),)),
            destination_fixture())))
        self.assertEqual(load_room_zplane_draft(updated, "Harbor", 2)[3], bytes(expected))
        with self.assertRaisesRegex(ValueError, "Entwurf"):
            commit_room_zplane_draft(updated, painted)
        for room_name, index in (("Harbor", 1), ("Harbor", 3), ("Harbor", 10),
                                 ("Harbor", True), ("Missing", 1)):
            with self.subTest(room=room_name, index=index), self.assertRaises(ValueError):
                new_room_zplane_draft(raw, room_name, index)
        first = new_room_zplane_draft(raw, "Cellar", 1)
        self.assertEqual(first[3], bytes(320 * 200))
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(parse_document(updated).rooms[0], Path(directory))
            from PIL import Image
            with Image.open(Path(directory) / "HarborZ02.bmp") as mask:
                self.assertEqual(mask.convert("L").getpixel((500, 80)), 255)
                self.assertEqual(mask.convert("L").getpixel((0, 0)), 0)

    @unittest.skipUnless(find_spec("PIL"), "Object mask preview requires optional studio Pillow")
    def test_visual_object_zplane_edits_are_isolated_by_state_and_layer(self):
        from adventure_studio.studio_sequences import (
            load_object_zplane_draft, paint_object_zplane_draft,
            render_object_zplane_draft, commit_object_zplane_draft)

        room = scrolling_fixture()
        original = next(h for h in room.hotspots if h.id == "Door")
        fields = tuple(prefix + "object_zplane" + suffix + "_pixels"
                       for prefix in ("", "open_", "third_")
                       for suffix in ("", "2", "3", "4"))
        door = replace(original, third_sprite_pixels=original.sprite_pixels,
                       **{field: bytes(256) for field in fields})
        room = replace(room, hotspots=tuple(door if h.id == "Door" else h for h in room.hotspots))
        raw = canonical_json(GameDocument("object_mask_drafts", (room, destination_fixture())))
        self.assertIsNone(load_object_zplane_draft(raw, "Harbor", "Key", 3, 1))
        self.assertIsNone(load_object_zplane_draft(raw, "Harbor", "Door", True, 1))
        self.assertIsNone(load_object_zplane_draft(raw, "Harbor", "Door", 1, 5))
        for state in (1, 2, 3):
            for layer in (1, 2, 3, 4):
                with self.subTest(state=state, layer=layer):
                    draft = load_object_zplane_draft(raw, "Harbor", "Door", state, layer)
                    before = render_object_zplane_draft(raw, draft)
                    painted = paint_object_zplane_draft(raw, draft, (0, 0), 2, True)
                    erased = paint_object_zplane_draft(raw, painted, (1, 1), 0, False)
                    preview = render_object_zplane_draft(raw, erased)
                    self.assertEqual(preview.size, (16, 16))
                    self.assertNotEqual(preview.getpixel((0, 0)), before.getpixel((0, 0)))
                    self.assertEqual(preview.getpixel((1, 1)), before.getpixel((1, 1)))
                    expected = bytes(int(x <= 2 and y <= 2 and (x, y) != (1, 1))
                                     for y in range(16) for x in range(16))
                    field = fields[(state - 1) * 4 + layer - 1]
                    updated = commit_object_zplane_draft(raw, erased)
                    expected_room = replace(room, hotspots=tuple(
                        replace(door, **{field: expected}) if h.id == "Door" else h
                        for h in room.hotspots))
                    self.assertEqual(parse_document(updated), replace(
                        parse_document(raw), rooms=(expected_room, destination_fixture())))
                    self.assertEqual(parse_document(raw).rooms[0], room)
                    with self.assertRaisesRegex(ValueError, "Entwurf"):
                        commit_object_zplane_draft(updated, erased)
        draft = load_object_zplane_draft(raw, "Harbor", "Door", 3, 4)
        for point, radius, value in (((16, 0), 0, True), ((0, 0), 33, True),
                                     ((0, 0), 0, 1)):
            with self.assertRaises(ValueError):
                paint_object_zplane_draft(raw, draft, point, radius, value)
        updated = commit_object_zplane_draft(raw, paint_object_zplane_draft(raw, draft, (8, 8), 0, True))
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(parse_document(updated).rooms[0], Path(directory))
            from PIL import Image
            with Image.open(Path(directory) / "DoorThirdZ04.bmp") as mask:
                self.assertEqual(mask.convert("L").getpixel((8, 8)), 255)
                self.assertEqual(mask.convert("L").getpixel((7, 8)), 0)

    @unittest.skipUnless(find_spec("PIL"), "Object mask preview requires optional studio Pillow")
    def test_create_object_zplane_without_png_preserves_independent_states(self):
        from adventure_studio.studio_sequences import (
            new_object_zplane_draft, load_object_zplane_draft, paint_object_zplane_draft,
            render_object_zplane_draft, commit_object_zplane_draft)

        room = scrolling_fixture()
        original = next(h for h in room.hotspots if h.id == "Door")
        door = replace(original, third_sprite_pixels=original.sprite_pixels)
        room = replace(room, hotspots=tuple(door if h.id == "Door" else h for h in room.hotspots))
        raw = canonical_json(GameDocument("new_object_masks", (room, destination_fixture())))
        expected = bytes(int(x <= 1 and y <= 1) for y in range(16) for x in range(16))
        for state, prefix in ((1, ""), (2, "open_"), (3, "third_")):
            for layer in (1, 2, 3, 4):
                with self.subTest(state=state, layer=layer):
                    if layer < 4:
                        with self.assertRaises(ValueError):
                            new_object_zplane_draft(raw, "Harbor", "Door", state, layer + 1)
                    self.assertIsNone(load_object_zplane_draft(raw, "Harbor", "Door", state, layer))
                    draft = new_object_zplane_draft(raw, "Harbor", "Door", state, layer)
                    self.assertIsNone(draft[6])
                    self.assertEqual(draft[7], bytes(256))
                    self.assertEqual(render_object_zplane_draft(raw, draft).size, (16, 16))
                    painted = paint_object_zplane_draft(raw, draft, (0, 0), 1, True)
                    self.assertEqual(painted[7], expected)
                    before = parse_document(raw)
                    field = prefix + "object_zplane" + (str(layer) if layer > 1 else "") + "_pixels"
                    changed = replace(next(h for h in before.rooms[0].hotspots if h.id == "Door"),
                                      **{field: expected})
                    updated = commit_object_zplane_draft(raw, painted)
                    self.assertEqual(parse_document(updated), replace(before, rooms=(
                        replace(before.rooms[0], hotspots=tuple(
                            changed if h.id == "Door" else h for h in before.rooms[0].hotspots)),
                        *before.rooms[1:])))
                    with self.assertRaisesRegex(ValueError, "Entwurf"):
                        commit_object_zplane_draft(updated, painted)
                    with self.assertRaises(ValueError):
                        new_object_zplane_draft(updated, "Harbor", "Door", state, layer)
                    raw = updated
        for hotspot, state, layer in (("Key", 2, 1), ("Missing", 1, 1),
                                       ("Door", 1, 5), ("Door", True, 1)):
            with self.assertRaises(ValueError):
                new_object_zplane_draft(raw, "Harbor", hotspot, state, layer)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(parse_document(raw).rooms[0], Path(directory))
            from PIL import Image
            with Image.open(Path(directory) / "DoorThirdZ04.bmp") as mask:
                self.assertEqual(mask.convert("L").getpixel((0, 0)), 255)
                self.assertEqual(mask.convert("L").getpixel((2, 2)), 0)

    def test_remove_room_zplane_requires_last_unreferenced_plane(self):
        from adventure_studio.studio_sequences import (
            load_room_zplane_draft, new_room_zplane_draft, remove_room_zplane,
            paint_room_zplane_draft, commit_room_zplane_draft)

        room = native_room()
        raw = canonical_json(GameDocument("remove_room_mask", (room, destination_fixture())))
        first = load_room_zplane_draft(raw, "Harbor", 1)
        with self.assertRaisesRegex(ValueError, "Walkbox"):
            remove_room_zplane(raw, first)
        second = new_room_zplane_draft(raw, "Harbor", 2)
        with self.assertRaises(ValueError):
            remove_room_zplane(raw, second)
        expanded = commit_room_zplane_draft(raw, second)
        with self.assertRaisesRegex(ValueError, "höchste"):
            remove_room_zplane(expanded, first)
        second = load_room_zplane_draft(expanded, "Harbor", 2)
        painted = paint_room_zplane_draft(expanded, second, (5, 5), 0, True)
        with self.assertRaises(ValueError):
            remove_room_zplane(expanded, painted)
        changed = commit_room_zplane_draft(expanded, painted)
        with self.assertRaisesRegex(ValueError, "Entwurf"):
            remove_room_zplane(changed, second)
        self.assertEqual(remove_room_zplane(expanded, second), raw)
        released = author_room_walkbox_zplane(raw, "Harbor", 2, 0)
        removed = remove_room_zplane(released, load_room_zplane_draft(released, "Harbor", 1))
        before = parse_document(released)
        self.assertEqual(parse_document(removed), replace(before, rooms=(
            replace(before.rooms[0], zplanes=()), before.rooms[1])))
        with self.assertRaises(ValueError):
            remove_room_zplane(removed, first)

    def test_remove_object_zplane_preserves_all_other_images_and_masks(self):
        from adventure_studio.studio_sequences import (
            load_object_zplane_draft, new_object_zplane_draft, remove_object_zplane,
            paint_object_zplane_draft, commit_object_zplane_draft)

        room = scrolling_fixture()
        original = next(h for h in room.hotspots if h.id == "Door")
        fields = tuple(prefix + "object_zplane" + suffix + "_pixels"
                       for prefix in ("", "open_", "third_")
                       for suffix in ("", "2", "3", "4"))
        door = replace(original, third_sprite_pixels=original.sprite_pixels,
                       **{field: bytes([1]) * 256 for field in fields})
        room = replace(room, hotspots=tuple(door if h.id == "Door" else h for h in room.hotspots))
        raw = canonical_json(GameDocument("remove_object_mask", (room, destination_fixture())))
        for state in (1, 2, 3):
            with self.assertRaisesRegex(ValueError, "höchste"):
                remove_object_zplane(raw, load_object_zplane_draft(raw, "Harbor", "Door", state, 3))
            for layer in (4, 3, 2, 1):
                draft = load_object_zplane_draft(raw, "Harbor", "Door", state, layer)
                painted = paint_object_zplane_draft(raw, draft, (5, 5), 0, False)
                with self.assertRaises(ValueError):
                    remove_object_zplane(raw, painted)
                changed = commit_object_zplane_draft(raw, painted)
                with self.assertRaisesRegex(ValueError, "Entwurf"):
                    remove_object_zplane(changed, draft)
                before = parse_document(raw)
                field = fields[(state - 1) * 4 + layer - 1]
                updated = remove_object_zplane(raw, draft)
                self.assertEqual(parse_document(updated), replace(before, rooms=(
                    replace(before.rooms[0], hotspots=tuple(
                        replace(h, **{field: None}) if h.id == "Door" else h
                        for h in before.rooms[0].hotspots)), before.rooms[1])))
                self.assertIsNone(load_object_zplane_draft(updated, "Harbor", "Door", state, layer))
                with self.assertRaises(ValueError):
                    remove_object_zplane(updated, draft)
                raw = updated
            with self.assertRaises(ValueError):
                remove_object_zplane(raw, new_object_zplane_draft(raw, "Harbor", "Door", state, 1))

    def test_walkbox_edit_fields_restore_existing_geometry_and_mask(self):
        from adventure_studio.studio_sequences import room_walkbox_form_values

        raw = canonical_json(GameDocument("walkbox_form", (
            native_room(), destination_fixture())))
        self.assertEqual(room_walkbox_form_values(raw, "Harbor", 1),
                         ("0,70; 120,70; 120,150; 0,150", 0))
        second = room_walkbox_form_values(raw, "Harbor", 2)
        self.assertEqual(second[1], 1)
        self.assertEqual(author_room_walkbox(raw, "Harbor", 2, second[0]), raw)
        triangle = author_room_walkbox(raw, "Harbor", 2, "120,70; 639,100; 120,150")
        self.assertEqual(room_walkbox_form_values(triangle, "Harbor", 2),
                         ("120,70; 639,100; 120,150", 1))
        self.assertEqual(room_walkbox_form_values(raw, "Harbor", 3), ("", None))
        other = parse_document(raw).rooms[1]
        self.assertEqual(room_walkbox_form_values(raw, other.name, 1), ("", None))
        with self.assertRaises(ValueError):
            room_walkbox_form_values(raw, "Harbor", 0)

    def test_triangle_walkbox_roundtrip_story_and_native_boxd(self):
        room = scrolling_fixture()
        raw = canonical_json(GameDocument("triangle_walkbox", (room, destination_fixture())))
        authored = author_room_walkbox(raw, "Harbor", 1,
                                      "0,70; 639,100; 0,150")
        triangle = ((0, 70), (639, 100), (0, 150), (0, 150))
        self.assertEqual(parse_document(authored).rooms[0].walkboxes[0].corners, triangle)
        self.assertEqual(parse_document(canonical_json(parse_document(authored)))
                         .rooms[0].walkboxes[0].corners, triangle)
        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
        composed = parse_document(compose_story_project(story, authored))
        harbor = next(item for item in composed.rooms if item.name == "Harbor")
        self.assertEqual(harbor.walkboxes[0].corners, triangle)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(harbor, Path(directory))
            payload = (Path(directory) / "Harbor.box").read_bytes()
            self.assertEqual(struct.unpack_from("<8h", payload, 9),
                             (0, 70, 639, 100, 0, 150, 0, 150))
        for bad in ("0,70; 639,100", "0,70; 110,100; 220,130",
                    "0,70; 0,150; 639,100", "0,70; 640,100; 0,150",
                    "0,70; 639,100; 0,70"):
            with self.subTest(corners=bad), self.assertRaises(ValueError):
                author_room_walkbox(raw, "Harbor", 1, bad)
        rectangle = author_room_walkbox(raw, "Harbor", 1,
                                         "0,70; 639,70; 639,150; 0,150")
        self.assertEqual(parse_document(rectangle).rooms[0].walkboxes[0].corners,
                         ((0, 70), (639, 70), (639, 150), (0, 150)))

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im01_second_zplane_independent_png_json_story_and_scummc(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im01_zp02", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = root / "im01-zp01.png"
            second = root / "im01-zp02.png"
            Image.new("L", (16, 16), 0).save(first)
            Image.new("L", (16, 16), 255).save(second)
            with self.assertRaisesRegex(ValueError, "ZP02 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(second), 1, 2)
            first_json = import_object_zplane(raw, "Harbor", "Door", str(first), 1)
            final_json = import_object_zplane(first_json, "Harbor", "Door", str(second), 1, 2)
            Image.new("L", (16, 16), 0).save(second)
            with self.assertRaisesRegex(ValueError, "ZP02 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(final_json, "Harbor", "Door", str(second), 2, 2)
            document = parse_document(final_json)
            hotspot = next(h for h in document.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(hotspot.object_zplane_pixels, bytes(256))
            self.assertEqual(hotspot.object_zplane2_pixels, bytes([1]) * 256)
            self.assertIsNone(hotspot.open_object_zplane_pixels)
            saved = parse_document(canonical_json(document))
            self.assertEqual(saved.rooms[0].hotspots[1].object_zplane2_pixels, bytes([1]) * 256)
            story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
            composed = parse_document(compose_story_project(story, final_json))
            door = next(h for r in composed.rooms if r.name == "Harbor"
                        for h in r.hotspots if h.id == "Door")
            self.assertEqual(door.object_zplane2_pixels, bytes([1]) * 256)
            write_room_sources(composed.rooms[0], root)
            script = (root / "Harbor.scc").read_text()
            self.assertIn('"DoorZ01.bmp", "DoorZ02.bmp"', script)
            self.assertTrue((root / "DoorZ01.bmp").is_file())
            self.assertTrue((root / "DoorZ02.bmp").is_file())
            no_second = parse_document(first_json)
            self.assertIsNone(no_second.rooms[0].hotspots[1].object_zplane2_pixels)
            with self.assertRaisesRegex(ValueError, "binary"):
                broken = replace(hotspot, object_zplane2_pixels=bytes([2]) * 256)
                write_room_sources(replace(document.rooms[0], hotspots=(
                    document.rooms[0].hotspots[0], broken)), root / "invalid")

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_im02_zp02_independent_png_json_story_and_native_export(self):
        from PIL import Image
        from adventure_studio.studio_sequences import import_object_zplane

        raw = canonical_json(GameDocument(
            "im02_zp02", (scrolling_fixture(), destination_fixture())))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            clear_png, masked_png = root / "clear.png", root / "masked.png"
            Image.new("L", (16, 16), 0).save(clear_png)
            Image.new("L", (16, 16), 255).save(masked_png)
            with self.assertRaisesRegex(ValueError, "ZP02 benötigt zuerst die vorherige Ebene"):
                import_object_zplane(raw, "Harbor", "Door", str(masked_png), 2, 2)
            base = import_object_zplane(raw, "Harbor", "Door", str(masked_png), 1, 1)
            base = import_object_zplane(base, "Harbor", "Door", str(clear_png), 2, 1)
            final = import_object_zplane(base, "Harbor", "Door", str(masked_png), 2, 2)
            imported = parse_document(final)
            obj = next(h for h in imported.rooms[0].hotspots if h.id == "Door")
            self.assertEqual(obj.object_zplane_pixels, bytes([1]) * 256)
            self.assertEqual(obj.open_object_zplane_pixels, bytes(256))
            self.assertEqual(obj.open_object_zplane2_pixels, bytes([1]) * 256)
            self.assertIsNone(obj.object_zplane2_pixels)
            story = (Path(__file__).resolve().parents[1] /
                     "examples" / "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, final))
            saved = next(h for r in composed.rooms if r.name == "Harbor"
                         for h in r.hotspots if h.id == "Door")
            self.assertEqual(saved.open_object_zplane2_pixels, obj.open_object_zplane2_pixels)
            write_room_sources(composed.rooms[0], root)
            self.assertIn('"DoorOpenZ01.bmp", "DoorOpenZ02.bmp"',
                          (root / "Harbor.scc").read_text(encoding="utf-8"))
            self.assertTrue((root / "DoorOpenZ01.bmp").is_file())
            self.assertTrue((root / "DoorOpenZ02.bmp").is_file())
            self.assertNotIn("open_object_zplane2_pixels", canonical_json(parse_document(base)))
            with self.assertRaisesRegex(ValueError, "binary"):
                broken = replace(obj, open_object_zplane2_pixels=bytes([2]) * 256)
                write_room_sources(replace(imported.rooms[0], hotspots=(
                    imported.rooms[0].hotspots[0], broken)), root / "invalid")
            Image.new("L", (8, 8), 255).save(masked_png)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_object_zplane(final, "Harbor", "Door", str(masked_png), 2, 2)

    def test_free_walkbox_polygon_authors_json_and_boxd(self):
        room = scrolling_fixture()
        raw = canonical_json(GameDocument("walkbox", (room, destination_fixture())))
        updated = author_room_walkbox(raw, "Harbor", 1,
                                      "20,75; 130,70; 145,145; 10,150")
        authored = parse_document(updated).rooms[0]
        self.assertEqual(authored.walkboxes[0].corners,
                         ((20, 75), (130, 70), (145, 145), (10, 150)))
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(authored, Path(directory))
            data = (Path(directory) / "Harbor.box").read_bytes()
            self.assertEqual(struct.unpack_from("<8h", data, 9),
                             (20, 75, 130, 70, 145, 145, 10, 150))
        with self.assertRaisesRegex(ValueError, "lückenlos"):
            author_room_walkbox(updated, "Harbor", 3,
                                "20,75; 130,70; 145,145; 10,150")
        with self.assertRaisesRegex(ValueError, "konvex"):
            author_room_walkbox(updated, "Harbor", 1,
                                "20,75; 130,70; 30,90; 10,150")
        with self.assertRaisesRegex(ValueError, "innerhalb"):
            author_room_walkbox(updated, "Harbor", 1,
                                "20,75; 700,70; 145,145; 10,150")

    def test_replace_walkbox_preserves_routes_and_story_composition(self):
        room = native_room()
        raw = canonical_json(GameDocument("walkbox", (room, destination_fixture())))
        updated = author_room_walkbox(raw, "Harbor", 1,
                                      "0,70; 120,70; 120,150; 0,150")
        authored = parse_document(updated).rooms[0]
        self.assertEqual(authored.box_routes, room.box_routes)
        self.assertEqual(authored.scale_slots, room.scale_slots)
        extended = author_room_walkbox(updated, "Harbor", 3,
                                       "120,150; 200,150; 200,199; 120,199")
        extra = parse_document(extended).rooms[0]
        self.assertEqual(extra.box_routes[:3],
                         tuple(row + (None,) for row in authored.box_routes))
        self.assertEqual(extra.box_routes[3], (None, None, None, 3))
        self.assertEqual(extra.walkboxes[:2], authored.walkboxes)
        self.assertEqual(extra.scale_slots, authored.scale_slots)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(extra, Path(directory))
            binary = (Path(directory) / "Harbor.box").read_bytes()
            offset = struct.unpack_from(">I", binary, 4)[0]
            self.assertEqual(binary[offset:offset + 4], b"BOXM")
        linked = parse_document(author_room_box_connections(
            extended, "Harbor", "1-2; 2-3")).rooms[0]
        self.assertEqual(linked.box_routes[1][3], 2)
        self.assertEqual(linked.box_routes[3][1], 2)
        self.assertEqual(linked.box_routes[1][2], authored.box_routes[1][2])
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        composed = parse_document(compose_story_project(story, updated))
        harbor = next(item for item in composed.rooms if item.name == "Harbor")
        self.assertEqual(harbor.walkboxes, authored.walkboxes)
        self.assertEqual(harbor.box_routes, authored.box_routes)

    def test_walkbox_edit_requires_explicit_disconnect_if_shared_edge_is_lost(self):
        raw = canonical_json(GameDocument("connected_edit",
                                          (scrolling_fixture(), destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,150; 110,150"),
                               (3, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        connected = author_room_box_connections(raw, "Harbor", "1-2; 2-3")
        original = parse_document(connected)
        # One remaining corner is not a traversable shared edge.
        for geometry in ("120,70; 240,70; 240,150; 120,150",
                         "110,70; 240,70; 240,150; 120,150"):
            with self.subTest(geometry=geometry), self.assertRaisesRegex(
                    ValueError, "BOXM-Verbindung 1-2.*gemeinsame Kante"):
                author_room_walkbox(connected, "Harbor", 2, geometry)
        # A partial shared edge is sufficient. Preserve all next hops.
        partial = author_room_walkbox(connected, "Harbor", 1,
                                     "0,80; 110,80; 110,140; 0,140")
        self.assertEqual(parse_document(partial).rooms[0].box_routes,
                         original.rooms[0].box_routes)
        disconnected = author_room_box_connections(connected, "Harbor", "2-3")
        moved = author_room_walkbox(disconnected, "Harbor", 2,
                                   "120,70; 240,70; 240,150; 120,150")
        room = parse_document(moved).rooms[0]
        self.assertIsNone(room.box_routes[1][2])
        self.assertEqual(room.box_routes[2][3], 3)
        self.assertEqual(room.walkboxes[0], original.rooms[0].walkboxes[0])
        self.assertEqual(room.walkboxes[2], original.rooms[0].walkboxes[2])
        restored = author_room_walkbox(moved, "Harbor", 2,
                                      "110,70; 240,70; 240,150; 110,150")
        self.assertEqual(author_room_box_connections(restored, "Harbor", "1-2; 2-3"), connected)

    def test_boxm_connections_author_next_hops_and_export(self):
        raw = canonical_json(GameDocument("boxm_routes",
                                          (scrolling_fixture(), destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,150; 110,150"),
                               (3, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        updated = author_room_box_connections(raw, "Harbor", "1-2; 2-3")
        room = parse_document(updated).rooms[0]
        self.assertEqual(room.box_routes[1][3], 2)
        self.assertEqual(room.box_routes[3][1], 2)
        self.assertEqual(room.box_routes[2][1], 1)
        self.assertEqual(room.box_routes[1][0], None)
        self.assertEqual(room.box_routes[0][0], 0)
        self.assertEqual(author_room_box_connections(updated, "Harbor", "2-3; 1-2"), updated)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(room, Path(directory))
            binary = (Path(directory) / "Harbor.box").read_bytes()
            boxd_size = struct.unpack_from(">I", binary, 4)[0]
            self.assertEqual(binary[boxd_size:boxd_size + 4], b"BOXM")
            self.assertIn(bytes((2, 3, 2)), binary[boxd_size:])
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        composed = parse_document(compose_story_project(story, updated))
        self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor").box_routes,
                         room.box_routes)

        disconnected = parse_document(author_room_box_connections(updated, "Harbor", "")).rooms[0]
        self.assertIsNone(disconnected.box_routes[1][2])
        self.assertEqual(disconnected.box_routes[1][1], 1)
        with self.assertRaisesRegex(ValueError, "gemeinsame Kante"):
            author_room_box_connections(updated, "Harbor", "1-3")
        with self.assertRaisesRegex(ValueError, "Ungültige"):
            author_room_box_connections(updated, "Harbor", "1-4")
        with self.assertRaisesRegex(ValueError, "ohne Selbstverbindung"):
            author_room_box_connections(updated, "Harbor", "2-2")
        self.assertEqual(parse_document(updated).rooms[0].walkboxes, room.walkboxes)

    def test_boxm_editor_restores_direct_links_without_inventing_edges(self):
        from adventure_studio.studio_sequences import room_box_connections_form_values

        raw = canonical_json(GameDocument("boxm_form",
                                          (scrolling_fixture(), destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,150; 110,150"),
                               (3, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        links, note = room_box_connections_form_values(raw, "Harbor")
        self.assertEqual(links, "")
        self.assertIn("Keine explizite", note)
        authored = author_room_box_connections(raw, "Harbor", "1-2; 2-3")
        links, note = room_box_connections_form_values(authored, "Harbor")
        self.assertEqual(links, "1-2; 2-3")
        self.assertEqual(note, "Gespeicherte BOXM-Matrix ist verlustfrei darstellbar.")
        self.assertEqual(author_room_box_connections(authored, "Harbor", links), authored)
        blocked = author_room_box_connections(authored, "Harbor", "")
        self.assertEqual(room_box_connections_form_values(blocked, "Harbor")[0], "")
        self.assertEqual(room_box_connections_form_values(blocked, "Harbor")[1],
                         "Gespeicherte BOXM-Matrix ist verlustfrei darstellbar.")
        self.assertEqual(room_box_connections_form_values(authored, "Cellar")[0], "")

        # Imported directed/noncanonical matrices remain intact until the
        # user explicitly rebuilds them. The editable links are not a claim
        # that the raw matrix can be reproduced.
        document = parse_document(authored)
        room = document.rooms[0]
        matrix = [list(row) for row in room.box_routes]
        matrix[2][1] = None
        imported = canonical_json(replace(document, rooms=(
            replace(room, box_routes=tuple(tuple(row) for row in matrix)),
            *document.rooms[1:])))
        links, note = room_box_connections_form_values(imported, "Harbor")
        self.assertEqual(links, "2-3")
        self.assertIn("nicht verlustfrei", note)
        self.assertEqual(parse_document(imported).rooms[0].box_routes[2][1], None)

    def test_branching_four_box_alternative_paths_survive_native_export(self):
        from adventure_studio.scumm_boxm_routing_probe import verify_branching_boxm

        raw = canonical_json(GameDocument("branching_routes",
                                          (scrolling_fixture(), destination_fixture())))
        for index, corners in (
                (1, "0,70; 110,70; 110,150; 0,150"),
                (2, "110,70; 240,70; 240,110; 110,110"),
                (3, "110,110; 240,110; 240,150; 110,150"),
                (4, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        upper = author_room_box_connections(raw, "Harbor", "1-2; 2-4")
        lower = author_room_box_connections(raw, "Harbor", "1-3; 3-4")
        upper_room = parse_document(upper).rooms[0]
        lower_room = parse_document(lower).rooms[0]
        self.assertEqual(upper_room.box_routes[1][4], 2)
        self.assertEqual(lower_room.box_routes[1][4], 3)
        self.assertEqual(upper_room.box_routes[4][1], 2)
        self.assertEqual(lower_room.box_routes[4][1], 3)
        self.assertEqual(len(upper_room.walkboxes), 4)
        self.assertEqual(parse_document(canonical_json(parse_document(upper))).rooms[0],
                         upper_room)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        saved = next(room for room in
                     parse_document(compose_story_project(story, lower)).rooms
                     if room.name == "Harbor")
        self.assertEqual(saved.box_routes, lower_room.box_routes)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(upper_room, Path(directory))
            binary_upper = (Path(directory) / "Harbor.box").read_bytes()
            write_room_sources(lower_room, Path(directory))
            binary_lower = (Path(directory) / "Harbor.box").read_bytes()
            self.assertNotEqual(binary_upper, binary_lower)
            self.assertIn(b"BOXM", binary_upper)
            self.assertIn(b"BOXM", binary_lower)
        with self.assertRaisesRegex(ValueError, "gemeinsame Kante"):
            author_room_box_connections(raw, "Harbor", "1-4")
        def scene(reached, matrix):
            return {"frame_report": {"scroll_color_signature_passed": reached},
                    "route_matrix": [list(row) for row in matrix]}
        blocked = parse_document(author_room_box_connections(raw, "Harbor", "")).rooms[0]
        result = verify_branching_boxm(
            scene(True, upper_room.box_routes), scene(True, lower_room.box_routes),
            scene(False, blocked.box_routes), 100)
        self.assertTrue(result["native_branching_boxm_passed"])
        with self.assertRaisesRegex(RuntimeError, "Both alternative"):
            verify_branching_boxm(scene(True, upper_room.box_routes),
                                  scene(False, lower_room.box_routes),
                                  scene(False, blocked.box_routes), 100)

    def test_five_box_t_branch_two_goals_persist_and_export(self):
        from adventure_studio.scumm_boxm_routing_probe import verify_two_goal_t_branch

        raw = canonical_json(GameDocument(
            "two_goal_t_branch", (scrolling_fixture(), destination_fixture())))
        for index, corners in (
                (1, "0,70; 110,70; 110,150; 0,150"),
                (2, "110,70; 240,70; 240,150; 110,150"),
                (3, "240,70; 360,70; 360,150; 240,150"),
                (4, "360,70; 639,70; 639,110; 360,110"),
                (5, "360,110; 639,110; 639,150; 360,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        connected = author_room_box_connections(raw, "Harbor", "1-2; 2-3; 3-4; 3-5")
        blocked = author_room_box_connections(raw, "Harbor", "1-2; 2-3; 3-4")
        room = parse_document(connected).rooms[0]
        blocked_room = parse_document(blocked).rooms[0]
        self.assertEqual(len(room.walkboxes), 5)
        self.assertEqual(room.box_routes[1][4], 2)
        self.assertEqual(room.box_routes[1][5], 2)
        self.assertEqual(room.box_routes[3][4], 4)
        self.assertEqual(room.box_routes[3][5], 5)
        self.assertIsNone(blocked_room.box_routes[1][5])
        self.assertEqual(blocked_room.box_routes[1][4], 2)
        self.assertEqual(parse_document(canonical_json(parse_document(connected))).rooms[0],
                         room)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        saved = next(r for r in parse_document(compose_story_project(story, connected)).rooms
                     if r.name == "Harbor")
        self.assertEqual(saved.box_routes, room.box_routes)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(room, Path(directory))
            first = (Path(directory) / "Harbor.box").read_bytes()
            write_room_sources(blocked_room, Path(directory))
            second = (Path(directory) / "Harbor.box").read_bytes()
            self.assertIn(b"BOXM", first)
            self.assertNotEqual(first, second)
        proof = verify_two_goal_t_branch(
            [list(r) for r in room.box_routes],
            [list(r) for r in blocked_room.box_routes], 140, 130, 120, 0)
        self.assertTrue(proof["native_two_goal_t_branch_passed"])
        with self.assertRaisesRegex(RuntimeError, "navigation absent"):
            verify_two_goal_t_branch(
                [list(r) for r in room.box_routes],
                [list(r) for r in blocked_room.box_routes], 140, 130, 120, 110)

    def test_six_box_cycle_alternate_studio_routes_native_export(self):
        from adventure_studio.scumm_boxm_routing_probe import verify_cyclic_six_box_detour

        raw = canonical_json(GameDocument(
            "six_box_cycle", (scrolling_fixture(), destination_fixture())))
        for index, corners in (
                (1, "0,70; 110,70; 110,150; 0,150"),
                (2, "110,70; 240,70; 240,110; 110,110"),
                (3, "110,110; 240,110; 240,150; 110,150"),
                (4, "240,70; 360,70; 360,110; 240,110"),
                (5, "240,110; 360,110; 360,150; 240,150"),
                (6, "360,70; 639,70; 639,150; 360,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        alternatives = (
            ("cycle-intact", "1-2; 2-4; 4-6; 1-3; 3-5; 5-6", 2, True),
            ("cycle-upper-blocked", "1-2; 4-6; 1-3; 3-5; 5-6", 3, True),
            ("cycle-lower-blocked", "1-2; 2-4; 4-6; 1-3; 5-6", 2, True),
            ("cycle-both-blocked", "1-2; 4-6; 1-3; 5-6", None, False),
        )
        variants = {}
        binary_variants = set()
        for name, connections, first_hop, reached in alternatives:
            authored = author_room_box_connections(raw, "Harbor", connections)
            room = parse_document(authored).rooms[0]
            self.assertEqual(len(room.walkboxes), 6)
            self.assertEqual(room.box_routes[1][6], first_hop)
            self.assertEqual(room.box_routes[6][1], (4 if first_hop == 2 else
                                                      5 if first_hop == 3 else None))
            self.assertEqual(parse_document(canonical_json(parse_document(authored))).rooms[0],
                             room)
            with tempfile.TemporaryDirectory() as directory:
                write_room_sources(room, Path(directory))
                data = (Path(directory) / "Harbor.box").read_bytes()
                self.assertIn(b"BOXM", data)
                binary_variants.add(data)
            variants[name] = {"route_matrix": [list(row) for row in room.box_routes],
                              "frame_report": {"scroll_color_signature_passed": reached}}
            if name == "cycle-upper-blocked":
                story = (Path(__file__).resolve().parents[1] / "examples" /
                         "mini_story_chain.json").read_text(encoding="utf-8")
                composed = parse_document(compose_story_project(story, authored))
                self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor").box_routes,
                                 room.box_routes)
        self.assertEqual(len(binary_variants), len(alternatives))
        verified = verify_cyclic_six_box_detour(variants, 180)
        self.assertTrue(verified["native_six_box_cycle_detour_passed"])
        with self.assertRaisesRegex(RuntimeError, "Actor reached"):
            invalid = dict(variants)
            invalid["cycle-both-blocked"] = {
                **variants["cycle-both-blocked"],
                "frame_report": {"scroll_color_signature_passed": True}}
            verify_cyclic_six_box_detour(invalid, 180)
        with self.assertRaisesRegex(ValueError, "gemeinsame Kante"):
            author_room_box_connections(raw, "Harbor", "1-6")

    def test_studio_authored_scal_json_story_and_native_box_encoding(self):
        base = native_room(occlusion=False, far_scale=255)
        raw = canonical_json(GameDocument("studio_scal", (base, destination_fixture())))
        updated = author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "1,2")
        room = parse_document(updated).rooms[0]
        self.assertEqual(room.scale_curves, (ScaleCurve(1, 80, 70, 255, 155),))
        self.assertEqual(tuple(box.scale_slot for box in room.walkboxes), (1, 1))
        self.assertEqual(room.box_routes, base.box_routes)
        self.assertIsNone(room.scale_slots)
        binary = _native_box_file(room)
        self.assertEqual(struct.unpack_from("<H", binary, 27)[0], 0x8000)
        self.assertEqual(struct.unpack_from("<H", binary, 48)[0], 0x8000)
        scal = binary.index(b"SCAL")
        self.assertEqual(struct.unpack_from("<HHHH", binary, scal + 8),
                         (80, 70, 255, 155))
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        composed = parse_document(compose_story_project(story, updated))
        self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor").scale_curves,
                         room.scale_curves)
        self.assertEqual(author_room_scale_curve(updated, "Harbor", 1, 80, 70, 255, 155, "1,2"),
                         updated)
        second = author_room_scale_curve(updated, "Harbor", 2, 120, 80, 220, 145, "2")
        assigned = parse_document(second).rooms[0]
        self.assertEqual(tuple(box.scale_slot for box in assigned.walkboxes), (1, 2))
        self.assertEqual([c.slot for c in assigned.scale_curves], [1, 2])

    def test_studio_scal_replaces_only_selected_slot_assignments(self):
        from adventure_studio.studio_sequences import room_scale_form_values

        base = native_room(occlusion=False, far_scale=255)
        raw = canonical_json(GameDocument("scale_unbind", (base, destination_fixture())))
        raw = author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "1,2")
        before = parse_document(raw)
        reduced = author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "1")
        room = parse_document(reduced).rooms[0]
        self.assertEqual(tuple(b.scale_slot for b in room.walkboxes), (1, None))
        self.assertEqual(room.walkboxes[1], replace(before.rooms[0].walkboxes[1], scale_slot=None))
        self.assertEqual(room.box_routes, before.rooms[0].box_routes)
        self.assertEqual(struct.unpack_from("<H", _native_box_file(room), 48)[0], 255)
        self.assertEqual(room_scale_form_values(reduced, "Harbor", 1)[-1], "1")
        separate = author_room_scale_curve(reduced, "Harbor", 2, 120, 80, 220, 145, "2")
        cleared = author_room_scale_curve(separate, "Harbor", 1, 80, 70, 255, 155, "")
        result = parse_document(cleared)
        self.assertEqual(tuple(b.scale_slot for b in result.rooms[0].walkboxes), (None, 2))
        self.assertEqual(result.rooms[0].scale_curves, parse_document(separate).rooms[0].scale_curves)
        self.assertEqual(result.rooms[0].walkboxes[1], parse_document(separate).rooms[0].walkboxes[1])
        self.assertEqual(result.rooms[0].box_routes, base.box_routes)
        self.assertEqual(result.rooms[1:], before.rooms[1:])
        self.assertEqual(room_scale_form_values(cleared, "Harbor", 1)[-1], "")
        self.assertEqual(author_room_scale_curve(cleared, "Harbor", 1,
                         *room_scale_form_values(cleared, "Harbor", 1)), cleared)
        with self.assertRaises(ValueError):
            author_room_scale_curve(cleared, "Harbor", 3, 80, 70, 255, 155, "")

    def test_studio_scal_form_reads_selected_room_and_slot(self):
        from adventure_studio.studio_sequences import room_scale_form_values

        raw = canonical_json(GameDocument("scale_form", (
            native_room(occlusion=False, far_scale=255), destination_fixture())))
        self.assertEqual(room_scale_form_values(raw, "Harbor", 1),
                         (80, 70, 255, 155, "1,2"))
        raw = author_room_scale_curve(raw, "Harbor", 1, 100, 75, 240, 150, "1,2")
        raw = author_room_scale_curve(raw, "Harbor", 2, 120, 80, 220, 145, "2")
        self.assertEqual(room_scale_form_values(raw, "Harbor", 1),
                         (100, 75, 240, 150, "1"))
        self.assertEqual(room_scale_form_values(raw, "Harbor", 2),
                         (120, 80, 220, 145, "2"))
        self.assertEqual(room_scale_form_values(raw, "Harbor", 3),
                         (80, 70, 255, 155, ""))
        other = parse_document(raw).rooms[1]
        self.assertEqual(room_scale_form_values(raw, other.name, 1),
                         (80, 70, 255, 155, ""))
        self.assertEqual(author_room_scale_curve(raw, "Harbor", 1,
                         *room_scale_form_values(raw, "Harbor", 1)), raw)
        with self.assertRaises(ValueError):
            room_scale_form_values(raw, "Harbor", 5)

    def test_studio_scal_rejects_invalid_and_nonzero_raw_curves(self):
        base = native_room()
        raw = canonical_json(GameDocument("bad_scal", (base, destination_fixture())))
        with self.assertRaisesRegex(ValueError, "Slot"):
            author_room_scale_curve(raw, "Harbor", 5, 80, 70, 255, 155, "1")
        with self.assertRaisesRegex(ValueError, "Skalierung"):
            author_room_scale_curve(raw, "Harbor", 1, 0, 70, 255, 155, "1")
        with self.assertRaisesRegex(ValueError, "eindeutig"):
            author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "1,1")
        with self.assertRaisesRegex(ValueError, "eindeutig"):
            author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "3")
        with self.assertRaisesRegex(ValueError, "nicht still"):
            dirty = replace(base, scale_slots=b"\x01" + bytes(31))
            author_room_scale_curve(
                canonical_json(GameDocument("dirty", (dirty, destination_fixture()))),
                "Harbor", 1, 80, 70, 255, 155, "1")

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_authored_png_mask_roundtrips_to_native_room_assets(self):
        from PIL import Image

        room = native_room(occlusion=False)
        raw = canonical_json(GameDocument("authored", (room, destination_fixture())))
        width, height = room.geometry.room_width, room.geometry.room_height
        with tempfile.TemporaryDirectory() as directory:
            png = Path(directory) / "author-mask.png"
            mask = Image.new("RGBA", (width, height), (0, 0, 0, 255))
            mask.putpixel((10, 20), (255, 255, 255, 255))
            mask.putpixel((11, 20), (255, 255, 255, 0))
            mask.save(png)
            updated = import_room_zplane(raw, room.name, 1, str(png))
            stored = parse_document(updated).rooms[0]
            self.assertEqual(stored.zplanes[0].pixels[20 * width + 10], 1)
            self.assertEqual(stored.zplanes[0].pixels[20 * width + 11], 0)
            self.assertEqual(sum(stored.zplanes[0].pixels), 1)
            write_room_sources(stored, Path(directory))
            self.assertIn('zplane = { "HarborZ01.bmp" };',
                          (Path(directory) / "Harbor.scc").read_text())
            self.assertTrue((Path(directory) / "HarborZ01.bmp").exists())
            with self.assertRaisesRegex(ValueError, "lückenlos"):
                import_room_zplane(updated, room.name, 3, str(png))
            mask.resize((width // 2, height)).save(png)
            with self.assertRaisesRegex(ValueError, "exakt"):
                import_room_zplane(updated, room.name, 2, str(png))

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_two_png_zplanes_can_be_selected_per_walkbox_without_losing_routes(self):
        from PIL import Image

        base = native_room(occlusion=False)
        raw = canonical_json(GameDocument("multi_z", (base, destination_fixture())))
        width, height = base.geometry.room_width, base.geometry.room_height
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.png"
            second = Path(directory) / "second.png"
            Image.new("L", (width, height), color=0).save(first)
            mask = Image.new("L", (width, height), color=0)
            mask.putpixel((540, 90), 255)
            mask.save(second)
            raw = import_room_zplane(raw, "Harbor", 1, str(first))
            raw = import_room_zplane(raw, "Harbor", 2, str(second))
            raw = author_room_walkbox_zplane(raw, "Harbor", 2, 2)
            room = parse_document(raw).rooms[0]
            self.assertEqual(len(room.zplanes), 2)
            self.assertEqual(tuple(box.mask for box in room.walkboxes), (0, 2))
            self.assertEqual(room.zplanes[1].pixels[90 * width + 540], 1)
            self.assertEqual(room.box_routes, base.box_routes)
            write_room_sources(room, Path(directory))
            source = (Path(directory) / "Harbor.scc").read_text()
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp"', source)
            self.assertTrue((Path(directory) / "HarborZ02.bmp").exists())
            binary = (Path(directory) / "Harbor.box").read_bytes()
            # 21-byte native box records: box 0 is reserved, box 2 starts at byte 30.
            self.assertEqual(binary[30 + 16], 2)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor").zplanes,
                             room.zplanes)
            self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor").walkboxes,
                             room.walkboxes)
            with self.assertRaisesRegex(ValueError, "vorhandene PNG"):
                author_room_walkbox_zplane(raw, "Harbor", 2, 3)
            with self.assertRaisesRegex(ValueError, "vorhandene Walkbox"):
                author_room_walkbox_zplane(raw, "Harbor", 3, 2)
            self.assertEqual(author_room_walkbox_zplane(raw, "Harbor", 2, 2), raw)

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_third_png_zplane_json_boxd_story_and_native_source(self):
        from PIL import Image
        from adventure_studio.scumm_multi_zplane_probe import verify_three_layer_occlusion

        room = native_room(occlusion=False)
        raw = canonical_json(GameDocument("three_zplanes", (room, destination_fixture())))
        width, height = room.geometry.room_width, room.geometry.room_height
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            for index in (1, 2, 3):
                png = directory / f"zplane-{index}.png"
                Image.new("L", (width, height), color=255 if index == 3 else 0).save(png)
                raw = import_room_zplane(raw, "Harbor", index, str(png))
            raw = author_room_walkbox_zplane(raw, "Harbor", 2, 3)
            authored = parse_document(raw).rooms[0]
            self.assertEqual(len(authored.zplanes), 3)
            self.assertEqual(tuple(p.index for p in authored.zplanes), (1, 2, 3))
            self.assertEqual(authored.walkboxes[1].mask, 3)
            self.assertEqual(authored.box_routes, room.box_routes)
            write_room_sources(authored, directory)
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp", "HarborZ03.bmp"',
                          (directory / "Harbor.scc").read_text())
            self.assertTrue((directory / "HarborZ03.bmp").exists())
            self.assertEqual((directory / "Harbor.box").read_bytes()[30 + 16], 3)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            saved = next(item for item in composed.rooms if item.name == "Harbor")
            self.assertEqual(saved.zplanes, authored.zplanes)
            self.assertEqual(saved.walkboxes, authored.walkboxes)
        self.assertTrue(verify_three_layer_occlusion(1200, 0, 0, 0)
                        ["three_layers_visually_verified"])
        with self.assertRaisesRegex(RuntimeError, "Third Z-plane occlusion absent"):
            verify_three_layer_occlusion(1200, 0, 0, 1100)

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_fourth_png_zplane_json_boxd_story_and_native_source(self):
        from PIL import Image
        from adventure_studio.scumm_multi_zplane_probe import verify_four_layer_occlusion

        room = native_room(occlusion=False)
        raw = canonical_json(GameDocument("four_zplanes", (room, destination_fixture())))
        width, height = room.geometry.room_width, room.geometry.room_height
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            for index in (1, 2, 3, 4):
                png = directory / f"zplane-{index}.png"
                Image.new("L", (width, height), color=255 if index == 4 else 0).save(png)
                raw = import_room_zplane(raw, "Harbor", index, str(png))
            raw = author_room_walkbox_zplane(raw, "Harbor", 2, 4)
            authored = parse_document(raw).rooms[0]
            self.assertEqual(tuple(p.index for p in authored.zplanes), (1, 2, 3, 4))
            self.assertEqual(authored.walkboxes[1].mask, 4)
            self.assertEqual(authored.box_routes, room.box_routes)
            write_room_sources(authored, directory)
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp", "HarborZ03.bmp", "HarborZ04.bmp"',
                          (directory / "Harbor.scc").read_text())
            self.assertTrue((directory / "HarborZ04.bmp").exists())
            self.assertEqual((directory / "Harbor.box").read_bytes()[30 + 16], 4)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            saved = next(item for item in
                         parse_document(compose_story_project(story, raw)).rooms
                         if item.name == "Harbor")
            self.assertEqual(saved.zplanes, authored.zplanes)
            self.assertEqual(saved.walkboxes, authored.walkboxes)
        self.assertTrue(verify_four_layer_occlusion(1200, 0, 0, 0, 0)
                        ["four_layers_visually_verified"])
        with self.assertRaisesRegex(RuntimeError, "Fourth Z-plane occlusion absent"):
            verify_four_layer_occlusion(1200, 0, 0, 0, 1100)

    def test_stock_v6_export_rejects_fifth_zplane_without_losing_studio_data(self):
        room = native_room(occlusion=False)
        width, height = room.geometry.room_width, room.geometry.room_height
        planes = tuple(ZPlane(index, bytes([index % 2]) * (width * height))
                       for index in range(1, 6))
        five = replace(room, zplanes=planes,
                       walkboxes=(room.walkboxes[0],
                                  replace(room.walkboxes[1], mask=5)))
        saved = canonical_json(GameDocument("authored_five_zplanes",
                                            (five, destination_fixture())))
        restored = parse_document(saved).rooms[0]
        self.assertEqual(restored.zplanes, planes)
        self.assertEqual(restored.walkboxes[1].mask, 5)
        self.assertEqual(parse_document(canonical_json(parse_document(saved))).rooms[0],
                         restored)
        with self.assertRaisesRegex(ValueError, "Stock ScummVM SCUMM v6.*ZP05"):
            scummc_room_source(restored)
        with self.assertRaisesRegex(ValueError, "ZP05"):
            _native_box_file(restored)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            with self.assertRaisesRegex(ValueError, "ZP05"):
                write_room_sources(restored, directory)
            self.assertEqual(list(directory.iterdir()), [])
            with self.assertRaisesRegex(ValueError, "ZP05"):
                write_game_sources((destination_fixture(), restored), directory)
            self.assertEqual(list(directory.iterdir()), [])

        four = replace(restored, zplanes=planes[:4],
                       walkboxes=(room.walkboxes[0],
                                  replace(room.walkboxes[1], mask=4)))
        self.assertIn('"HarborZ04.bmp"', scummc_room_source(four))
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            write_room_sources(four, directory)
            self.assertTrue((directory / "HarborZ04.bmp").is_file())
            self.assertEqual((directory / "Harbor.box").read_bytes()[30 + 16], 4)
        unsupported_box = replace(four,
                                  walkboxes=(four.walkboxes[0],
                                             replace(four.walkboxes[1], mask=5)))
        with self.assertRaisesRegex(ValueError, "walkbox 2.*ZP05"):
            scummc_room_source(unsupported_box)
        with self.assertRaisesRegex(ValueError, "walkbox 2.*ZP05"):
            _native_box_file(unsupported_box)

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_simultaneous_two_zplanes_on_connected_walkboxes_json_story_and_boxd(self):
        from PIL import Image
        from adventure_studio.scumm_simultaneous_zplane_probe import verify_simultaneous_masks

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("two_masks_one_room",
                                          (room, destination_fixture())))
        for index, corners in (
                (1, "0,70; 240,70; 240,150; 0,150"),
                (2, "240,70; 400,70; 400,150; 240,150"),
                (3, "400,70; 639,70; 639,150; 400,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor", "1-2; 2-3")
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            for index in (1, 2):
                png = root / f"independent-{index}.png"
                Image.new("L", (room.geometry.room_width, room.geometry.room_height),
                          color=255 if index == 1 else 0).save(png)
                raw = import_room_zplane(raw, "Harbor", index, str(png))
            raw = author_room_walkbox_zplane(raw, "Harbor", 2, 1)
            raw = author_room_walkbox_zplane(raw, "Harbor", 3, 2)
            authored = parse_document(raw).rooms[0]
            self.assertEqual(len(authored.zplanes), 2)
            self.assertEqual([box.mask for box in authored.walkboxes], [0, 1, 2])
            self.assertEqual(authored.box_routes[1][3], 2)
            self.assertEqual(authored.box_routes[3][1], 2)
            self.assertEqual(parse_document(canonical_json(parse_document(raw))).rooms[0],
                             authored)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            saved = next(r for r in parse_document(compose_story_project(story, raw)).rooms
                         if r.name == "Harbor")
            self.assertEqual(saved.zplanes, authored.zplanes)
            self.assertEqual(saved.walkboxes, authored.walkboxes)
            write_room_sources(saved, root)
            source = (root / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp"', source)
            self.assertEqual((root / "Harbor.box").read_bytes()[30 + 16], 1)
            self.assertEqual((root / "Harbor.box").read_bytes()[30 + 21 + 16], 2)
            self.assertTrue((root / "HarborZ01.bmp").is_file())
            self.assertTrue((root / "HarborZ02.bmp").is_file())

        def frame(mid, far, ret):
            return {"walkbox_masks": [0, 1, 2],
                    "frame_report": {"scroll_color_signature_passed": True},
                    "middle_pixels": mid, "far_pixels": far, "return_pixels": ret}
        variants = {"both": frame(0, 0, 0),
                    "first-only": frame(0, 1200, 1200),
                    "second-only": frame(1200, 0, 0),
                    "clear": frame(1200, 1200, 1200)}
        self.assertTrue(verify_simultaneous_masks(variants)
                        ["native_simultaneous_room_masks_passed"])
        failed = dict(variants)
        failed["both"] = frame(1200, 0, 0)
        with self.assertRaisesRegex(RuntimeError, "not selective"):
            verify_simultaneous_masks(failed)

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_three_simultaneous_png_walkboxes_roundtrip_boxd_and_native_comparison(self):
        from PIL import Image
        from adventure_studio.scumm_three_simultaneous_zplane_probe import verify_simultaneous_three_masks

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("three_masks_same_game",
                                          (room, destination_fixture())))
        for index, corners in (
                (1, "0,70; 160,70; 160,150; 0,150"),
                (2, "160,70; 320,70; 320,150; 160,150"),
                (3, "320,70; 400,70; 400,150; 320,150"),
                (4, "400,70; 639,70; 639,150; 400,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor", "1-2; 2-3; 3-4")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index in (1, 2, 3):
                png = root / f"zplane-{index}.png"
                Image.new("L", (room.geometry.room_width, room.geometry.room_height),
                          color=255 if index == 2 else 0).save(png)
                raw = import_room_zplane(raw, "Harbor", index, str(png))
                raw = author_room_walkbox_zplane(raw, "Harbor", index + 1, index)
            authored = parse_document(raw).rooms[0]
            self.assertEqual([box.mask for box in authored.walkboxes], [0, 1, 2, 3])
            self.assertEqual(authored.box_routes[1][4], 2)
            self.assertEqual(authored.box_routes[4][1], 3)
            self.assertEqual(parse_document(canonical_json(parse_document(raw))).rooms[0],
                             authored)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            saved = next(r for r in composed.rooms if r.name == "Harbor")
            self.assertEqual(saved.zplanes, authored.zplanes)
            self.assertEqual(saved.walkboxes, authored.walkboxes)
            write_room_sources(saved, root)
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp", "HarborZ03.bmp"',
                          (root / "Harbor.scc").read_text(encoding="utf-8"))
            native = (root / "Harbor.box").read_bytes()
            self.assertEqual([native[8 + 21 * index + 1 + 16] for index in range(4)],
                             [0, 1, 2, 3])
            self.assertTrue(all((root / f"HarborZ{index:02d}.bmp").is_file()
                                for index in (1, 2, 3)))

        def frame(second, third, fourth, third_return=0, fourth_return=0):
            return {"walkbox_masks": [0, 1, 2, 3],
                    "frame_report": {"scroll_color_signature_passed": True},
                    "second_pixels": second, "third_pixels": third,
                    "fourth_pixels": fourth,
                    "third_return_pixels": third_return,
                    "fourth_return_pixels": fourth_return}
        variants = {
            "all": frame(0, 0, 0, 0, 0),
            "first-only": frame(1200 // 12, 1200, 1200, 1200, 1200),
            "second-only": frame(1200, 0, 1200, 0, 1200),
            "third-only": frame(1200, 1200, 0, 1200, 0),
            "clear": frame(1200, 1200, 1200, 1200, 1200),
        }
        self.assertTrue(verify_simultaneous_three_masks(variants)
                        ["native_simultaneous_three_room_masks_passed"])
        missing = dict(variants)
        missing["all"] = frame(1200, 0, 0, 0, 0)
        with self.assertRaisesRegex(RuntimeError, "Three simultaneous masks failed"):
            verify_simultaneous_three_masks(missing)

    @unittest.skipUnless(find_spec("PIL"), "PNG authoring requires optional studio Pillow")
    def test_four_simultaneous_png_walkboxes_roundtrip_boxd_and_native_comparison(self):
        from PIL import Image
        from adventure_studio.scumm_four_simultaneous_zplane_probe import verify_simultaneous_four_masks

        room = scrolling_fixture()
        raw = canonical_json(GameDocument("four_masks_same_game",
                                          (room, destination_fixture())))
        for index, corners in (
                (1, "0,70; 160,70; 160,150; 0,150"),
                (2, "160,70; 320,70; 320,150; 160,150"),
                (3, "320,70; 400,70; 400,150; 320,150"),
                (4, "400,70; 520,70; 520,150; 400,150"),
            (5, "520,70; 639,70; 639,150; 520,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor", "1-2; 2-3; 3-4; 4-5")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index in (1, 2, 3, 4):
                png = root / f"zplane-{index}.png"
                Image.new("L", (room.geometry.room_width, room.geometry.room_height),
                          color=255 if index == 4 else 0).save(png)
                raw = import_room_zplane(raw, "Harbor", index, str(png))
                raw = author_room_walkbox_zplane(raw, "Harbor", index + 1, index)
            authored = parse_document(raw).rooms[0]
            self.assertEqual([box.mask for box in authored.walkboxes], [0, 1, 2, 3, 4])
            self.assertEqual(authored.box_routes[1][5], 2)
            self.assertEqual(authored.box_routes[5][1], 4)
            self.assertEqual(parse_document(canonical_json(parse_document(raw))).rooms[0],
                             authored)
            story = (Path(__file__).resolve().parents[1] / "examples" /
                     "mini_story_chain.json").read_text(encoding="utf-8")
            composed = parse_document(compose_story_project(story, raw))
            saved = next(r for r in composed.rooms if r.name == "Harbor")
            self.assertEqual(saved.zplanes, authored.zplanes)
            self.assertEqual(saved.walkboxes, authored.walkboxes)
            write_room_sources(saved, root)
            self.assertIn('"HarborZ01.bmp", "HarborZ02.bmp", "HarborZ03.bmp", "HarborZ04.bmp"',
                          (root / "Harbor.scc").read_text(encoding="utf-8"))
            native = (root / "Harbor.box").read_bytes()
            self.assertEqual([native[8 + 21 * index + 1 + 16] for index in range(5)],
                             [0, 1, 2, 3, 4])
            self.assertTrue(all((root / f"HarborZ{index:02d}.bmp").is_file()
                                for index in (1, 2, 3, 4)))

        def frame(second, third, fourth, fifth, fourth_return=0, fifth_return=0):
            return {"walkbox_masks": [0, 1, 2, 3, 4],
                    "frame_report": {"scroll_color_signature_passed": True},
                    "second_pixels": second, "third_pixels": third,
                    "fourth_pixels": fourth, "fifth_pixels": fifth,
                    "fourth_return_pixels": fourth_return,
                    "fifth_return_pixels": fifth_return}
        variants = {
            "all": frame(0, 0, 0, 0, 0, 0),
            "first-only": frame(0, 1200, 1200, 1200, 1200, 1200),
            "second-only": frame(1200, 0, 1200, 1200, 1200, 1200),
            "third-only": frame(1200, 1200, 0, 1200, 0, 1200),
            "fourth-only": frame(1200, 1200, 1200, 0, 1200, 0),
            "clear": frame(1200, 1200, 1200, 1200, 1200, 1200),
        }
        self.assertTrue(verify_simultaneous_four_masks(variants)
                        ["native_simultaneous_four_room_masks_passed"])
        missing = dict(variants)
        missing["all"] = frame(1200, 0, 0, 0, 0, 0)
        with self.assertRaisesRegex(RuntimeError, "Four simultaneous masks failed"):
            verify_simultaneous_four_masks(missing)

    def test_project_json_roundtrip_preserves_native_assets(self):
        document = GameDocument("native", (native_room(), destination_fixture()))
        self.assertEqual(parse_document(canonical_json(document)), document)

    def test_emitted_scummc_source_and_bmp_and_box_chunks(self):
        room = native_room()
        source = scummc_room_source(room)
        self.assertIn('zplane = { "HarborZ01.bmp" };', source)
        self.assertIn('boxd = "Harbor.box";', source)
        with tempfile.TemporaryDirectory() as directory:
            write_room_sources(room, Path(directory))
            mask = (Path(directory) / "HarborZ01.bmp").read_bytes()
            self.assertEqual(struct.unpack_from("<ii", mask, 18),
                             (room.geometry.room_width, room.geometry.room_height))
            self.assertEqual(struct.unpack_from("<I", mask, 46)[0], 2)
            data = (Path(directory) / "Harbor.box").read_bytes()
            self.assertEqual(data[:4], b"boxd")
            boxd_length = struct.unpack_from(">I", data, 4)[0]
            self.assertEqual(boxd_length, 8 + 21 * 2)
            self.assertEqual(data[boxd_length:boxd_length + 4], b"BOXM")
            boxm_length = struct.unpack_from(">I", data, boxd_length + 4)[0]
            self.assertEqual(data[boxd_length + boxm_length:boxd_length + boxm_length + 4], b"SCAL")
            self.assertEqual(struct.unpack_from(">I", data, boxd_length + boxm_length + 4)[0], 40)

    def test_invalid_zplane_and_routes_fail_before_writing(self):
        room = native_room()
        with self.assertRaisesRegex(ValueError, "Z-plane"):
            scummc_room_source(replace(room, zplanes=(ZPlane(2, b"\x00"),)))
        with self.assertRaisesRegex(ValueError, "BOXM"):
            _native_box_file(replace(room, box_routes=((0,),)))
        with self.assertRaisesRegex(ValueError, "SCAL"):
            _native_box_file(replace(room, scale_slots=b"bad"))

    def test_control_variants_isolate_mask_and_scale(self):
        masked = native_room()
        clear = native_room(occlusion=False)
        fullscale = native_room(occlusion=False, far_scale=255)
        self.assertEqual(masked.walkboxes, clear.walkboxes)
        self.assertNotEqual(masked.zplanes[0].pixels, clear.zplanes[0].pixels)
        self.assertEqual(clear.zplanes, fullscale.zplanes)
        self.assertEqual(fullscale.walkboxes[-1].scale, 255)
        self.assertEqual(clear.walkboxes[-1].scale, 180)
        self.assertIn("setActorFollowBoxes();", scummc_room_source(masked))
        self.assertNotIn("setActorIgnoreBoxes();", scummc_room_source(masked))
        self.assertIn("setActorIgnoreBoxes();", scummc_room_source(scrolling_fixture()))

    def test_native_scal_curve_and_box_reference_are_encoded(self):
        room = perspective_room(target_y=145)
        binary = _native_box_file(room)
        self.assertEqual(struct.unpack_from("<H", binary, 27)[0], 0x8000)
        self.assertEqual(struct.unpack_from("<H", binary, 48)[0], 0x8000)
        scal = binary.index(b"SCAL")
        self.assertEqual(struct.unpack_from(">I", binary, scal + 4)[0], 40)
        self.assertEqual(struct.unpack_from("<HHHH", binary, scal + 8),
                         (80, 70, 255, 155))
        self.assertEqual(binary[scal + 16:scal + 40], bytes(24))
        self.assertIn("walkActorTo(VAR_EGO, 540, 145);", scummc_room_source(room))
        document = GameDocument("curve", (room, destination_fixture()))
        self.assertEqual(parse_document(canonical_json(document)), document)

    def test_rejects_invalid_native_scal_curve_contracts(self):
        room = perspective_room()
        with self.assertRaisesRegex(ValueError, "undefined SCAL curve"):
            _native_box_file(replace(room, scale_curves=()))
        with self.assertRaisesRegex(ValueError, "Invalid SCAL curve"):
            _native_box_file(replace(room, scale_curves=(ScaleCurve(1, 80, 130, 255, 70),)))
        with self.assertRaisesRegex(ValueError, "Raw SCAL"):
            _native_box_file(replace(room, scale_slots=bytes(32)))
        with self.assertRaisesRegex(ValueError, "Demo walk Y"):
            scummc_room_source(replace(room, demo_walk_to_y=999))

    def test_r09_door_use_dynamically_rebuilds_native_walkbox_routes(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        base = scrolling_fixture()
        door = next(h for h in base.hotspots if h.id == "Door")
        room = replace(
            base,
            hotspots=tuple(replace(h, exit_destination=None) if h.id == door.id else h
                           for h in base.hotspots),
            demo_walk_to_x=None,
        )
        raw = canonical_json(GameDocument("r09_dynamic_walkbox", (room, destination_fixture())))
        for index, corners in (
                (1, "0,70; 110,70; 110,150; 0,150"),
                (2, "110,70; 240,70; 240,108; 110,108"),
                (3, "110,112; 240,112; 240,150; 110,150"),
                (4, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor",
                                           "1-2; 2-4; 1-3; 3-4")
        authored = author_room_walkbox_gate(raw, "Harbor", "Door", 2)
        saved = parse_document(authored).rooms[0]
        self.assertEqual(saved.use_rules[0].unlock_walkbox, 2)
        self.assertEqual(saved.box_routes[1][4], 2)
        self.assertEqual(parse_document(canonical_json(parse_document(authored))).rooms[0],
                         saved)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        composed = parse_document(compose_story_project(story, authored))
        self.assertEqual(next(r for r in composed.rooms if r.name == "Harbor")
                         .use_rules[0].unlock_walkbox, 2)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            write_room_sources(saved, target)
            source = (target / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn("setBoxFlags([2],128);", source)
            self.assertIn("setBoxFlags([2],0);", source)
            self.assertEqual(source.count("createBoxMatrix();"), 2)
            self.assertLess(source.index("setObjectState(objA,2);"),
                            source.index("setBoxFlags([2],0);"))
            native = (target / "Harbor.box").read_bytes()
            self.assertIn(b"boxd", native)
        legacy = parse_document(raw).rooms[0]
        self.assertIsNone(legacy.use_rules[0].unlock_walkbox)
        self.assertNotIn('"unlock_walkbox"', raw)
        with self.assertRaisesRegex(ValueError, "Walkbox-Nummer"):
            author_room_walkbox_gate(raw, "Harbor", "Door", 5)
        with self.assertRaisesRegex(ValueError, "Tür benötigt"):
            author_room_walkbox_gate(raw, "Harbor", "Key", 2)
        invalid = replace(saved, use_rules=(replace(saved.use_rules[0], unlock_walkbox=9),))
        with self.assertRaisesRegex(ValueError, "Walkbox unlock"):
            scummc_room_source(invalid)

    def test_r09_reversible_walkbox_gate_preserves_studio_json_story_and_native_flag_cycles(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        room = scrolling_fixture()
        room = replace(room, hotspots=tuple(replace(h, exit_destination=None)
                                             if h.id == "Door" else h for h in room.hotspots),
                       demo_walk_to_x=None)
        raw = canonical_json(GameDocument("reversible_native_gate",
                                          (room, destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,108; 110,108"),
                               (3, "110,112; 240,112; 240,150; 110,150"),
                               (4, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor", "1-2; 2-4; 1-3; 3-4")
        # Guard the existing R06 walkbox Z-plane path against unrelated R09 validation.
        raw = author_room_walkbox_zplane(raw, "Harbor", 2, 0)
        toggled = author_room_walkbox_gate(raw, "Harbor", "Door", 2, reversible=True)
        saved = parse_document(toggled).rooms[0]
        self.assertTrue(saved.use_rules[0].reversible_walkbox)
        self.assertEqual(saved.use_rules[0].unlock_walkbox, 2)
        self.assertEqual(parse_document(canonical_json(parse_document(toggled))).rooms[0], saved)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        composed = parse_document(compose_story_project(story, toggled))
        self.assertTrue(composed.rooms[0].use_rules[0].reversible_walkbox)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            write_room_sources(saved, target)
            source = (target / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn("if(getObjectState(objA) == 2) {", source)
            self.assertIn("setObjectState(objA,1);", source)
            self.assertIn("setBoxFlags([2],128);", source)
            self.assertIn("setObjectState(objA,2);", source)
            self.assertIn("setBoxFlags([2],0);", source)
            self.assertEqual(source.count("createBoxMatrix();"), 2)
        old = author_room_walkbox_gate(raw, "Harbor", "Door", 2)
        self.assertNotIn('"reversible_walkbox"', old)
        self.assertFalse(parse_document(old).rooms[0].use_rules[0].reversible_walkbox)
        with self.assertRaisesRegex(ValueError, "Reversible door"):
            scummc_room_source(replace(room, use_rules=(
                replace(room.use_rules[0], reversible_walkbox=True),)))
        with self.assertRaisesRegex(ValueError, "Reversibles Tür-Gate muss ein Wahrheitswert sein"):
            author_room_walkbox_gate(raw, "Harbor", "Door", 2, reversible=1)

    def test_r09_gate_preserves_native_box_flags_and_other_authored_metadata(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        base = native_room()
        base = replace(base, demo_walk_to_x=None,
                       hotspots=tuple(replace(h, exit_destination=None) if h.id == "Door"
                                      else h for h in base.hotspots),
                       walkboxes=(base.walkboxes[0], replace(base.walkboxes[1], flags=1)))
        raw = canonical_json(GameDocument("gate_flags", (base, destination_fixture())))
        scaled = author_room_scale_curve(raw, "Harbor", 1, 80, 70, 255, 155, "2")
        for reversible in (False, True):
            with self.subTest(reversible=reversible):
                gated = author_room_walkbox_gate(scaled, "Harbor", "Door", 2, reversible)
                edited = author_room_walkbox(gated, "Harbor", 2,
                                             "120,70; 620,80; 639,150; 120,150")
                before, after = parse_document(gated), parse_document(edited)
                room = before.rooms[0]
                self.assertEqual(after, replace(before, rooms=(
                    replace(room, walkboxes=(room.walkboxes[0], replace(
                        room.walkboxes[1], corners=((120, 70), (620, 80), (639, 150), (120, 150))))),
                    *before.rooms[1:])))
                saved = after.rooms[0]
                self.assertEqual((saved.walkboxes[1].mask, saved.walkboxes[1].flags,
                                  saved.walkboxes[1].scale_slot), (1, 1, 1))
                self.assertEqual(saved.use_rules[0].unlock_walkbox, 2)
                self.assertEqual(saved.use_rules[0].reversible_walkbox, reversible)
                source = scummc_room_source(saved)
                self.assertEqual(source.count("setBoxFlags([2],1);"), 2)
                self.assertEqual(source.count("setBoxFlags([2],129);"), 2 if reversible else 1)
                self.assertNotIn("setBoxFlags([2],0);", source)
                self.assertNotIn("setBoxFlags([2],128);", source)
                self.assertEqual(source.count("createBoxMatrix();"), 2)

    def test_r09_native_rebuild_rejects_omitted_touching_edges(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        raw = canonical_json(GameDocument("gate_routes", (scrolling_fixture(), destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,150; 110,150"),
                               (3, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        separated = author_room_box_connections(raw, "Harbor", "1-2")
        # A static BOXM may intentionally leave touching boxes disconnected.
        scummc_room_source(parse_document(separated).rooms[0])
        for incomplete in (raw, separated):
            gated = author_room_walkbox_gate(incomplete, "Harbor", "Door", 2, reversible=True)
            with self.subTest(incomplete=incomplete == raw), self.assertRaisesRegex(
                    ValueError, "createBoxMatrix.*BOXM"):
                scummc_room_source(parse_document(gated).rooms[0])
        # Connecting every geometric neighbor is a valid native gate layout.
        connected = author_room_box_connections(separated, "Harbor", "1-2; 2-3")
        gated = author_room_walkbox_gate(connected, "Harbor", "Door", 2, reversible=True)
        self.assertIn("createBoxMatrix();", scummc_room_source(parse_document(gated).rooms[0]))
        # Alternatively, actually separate the polygons before enabling a gate.
        gap = author_room_walkbox(separated, "Harbor", 3, "250,70; 639,70; 639,150; 250,150")
        gated_gap = author_room_walkbox_gate(gap, "Harbor", "Door", 2, reversible=True)
        self.assertIn("createBoxMatrix();", scummc_room_source(parse_document(gated_gap).rooms[0]))

    def test_r09_native_rebuild_rejects_diagonal_authored_connection(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        raw = canonical_json(GameDocument("diagonal_gate", (scrolling_fixture(), destination_fixture())))
        raw = author_room_walkbox(raw, "Harbor", 1, "0,70; 110,70; 150,150; 0,150")
        raw = author_room_walkbox(raw, "Harbor", 2, "110,70; 639,70; 639,150; 150,150")
        raw = author_room_box_connections(raw, "Harbor", "1-2")
        scummc_room_source(parse_document(raw).rooms[0])
        gated = author_room_walkbox_gate(raw, "Harbor", "Door", 2)
        with self.assertRaisesRegex(ValueError, "createBoxMatrix.*BOXM.*1-2"):
            scummc_room_source(parse_document(gated).rooms[0])

    def test_r09_native_rebuild_respects_matrix_capacity_including_box_zero(self):
        from adventure_studio.scumm_assets import Walkbox
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        def project(count, dense=False):
            boxes = tuple(Walkbox(((x, 80), (x + 1, 80), (x + 1, 81), (x, 81)))
                          for x in (0 if dense else 2 * i for i in range(count)))
            routes = tuple(tuple(j if i == j or (dense and i and j) else None
                                 for j in range(count + 1)) for i in range(count + 1))
            room = replace(scrolling_fixture(), walkboxes=boxes, box_routes=routes)
            return canonical_json(GameDocument("gate_capacity", (room, destination_fixture())))

        for count, dense, allowed, message in (
                (63, False, True, ""),
                (64, False, False, "createBoxMatrix.*63"),
                (25, True, True, ""),
                (26, True, False, "createBoxMatrix.*2000")):
            with self.subTest(count=count, dense=dense):
                raw = project(count, dense)
                gated = author_room_walkbox_gate(raw, "Harbor", "Door", 1)
                room = parse_document(gated).rooms[0]
                self.assertEqual(len(room.walkboxes), count)
                if allowed:
                    self.assertIn("createBoxMatrix();", scummc_room_source(room))
                else:
                    with self.assertRaisesRegex(ValueError, message):
                        scummc_room_source(room)
                # The fixed runtime rebuild buffers do not constrain static
                # BOXM export or editable document persistence.
                self.assertNotIn("createBoxMatrix();", scummc_room_source(
                    parse_document(raw).rooms[0]))

    def test_r09_gate_form_reads_selected_door_and_saved_mode(self):
        from adventure_studio.scumm_assets import UseRule
        from adventure_studio.studio_sequences import (
            author_room_walkbox_gate, room_walkbox_gate_form_values)

        base = scrolling_fixture()
        door = next(h for h in base.hotspots if h.id == "Door")
        room = replace(base, demo_walk_to_x=None,
                       hotspots=base.hotspots + (replace(door, id="SideDoor", x=520,
                                                         exit_destination=None),),
                       use_rules=base.use_rules + (UseRule("Key", "SideDoor", "Open.",
                                                          open_target=True),))
        raw = canonical_json(GameDocument("gate_form", (room, destination_fixture())))
        for index, corners in ((1, "0,70; 110,70; 110,150; 0,150"),
                               (2, "110,70; 240,70; 240,150; 110,150"),
                               (3, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor", "1-2; 2-3")
        self.assertEqual(room_walkbox_gate_form_values(raw, "Harbor"),
                         (("Door", "SideDoor"), "Door", None, False))
        raw = author_room_walkbox_gate(raw, "Harbor", "SideDoor", 3, reversible=True)
        self.assertEqual(room_walkbox_gate_form_values(raw, "Harbor"),
                         (("Door", "SideDoor"), "SideDoor", 3, True))
        self.assertEqual(room_walkbox_gate_form_values(raw, "Harbor", "Door"),
                         (("Door", "SideDoor"), "Door", None, False))
        raw = author_room_walkbox_gate(raw, "Harbor", "Door", 2)
        self.assertEqual(room_walkbox_gate_form_values(raw, "Harbor", "Door"),
                         (("Door", "SideDoor"), "Door", 2, False))
        self.assertEqual(room_walkbox_gate_form_values(raw, "Harbor", "SideDoor"),
                         (("Door", "SideDoor"), "SideDoor", 3, True))
        self.assertEqual(room_walkbox_gate_form_values(raw, "Cellar"),
                         ((), None, None, False))
        toggled = author_room_walkbox_gate(raw, "Harbor", "Door", 2, reversible=True)
        self.assertEqual(room_walkbox_gate_form_values(toggled, "Harbor", "Door"),
                         (("Door", "SideDoor"), "Door", 2, True))
        self.assertEqual(parse_document(toggled).rooms[0].walkboxes,
                         parse_document(raw).rooms[0].walkboxes)
        self.assertEqual(parse_document(toggled).rooms[0].box_routes,
                         parse_document(raw).rooms[0].box_routes)
        with self.assertRaisesRegex(ValueError, "bereits einer anderen Tür"):
            author_room_walkbox_gate(toggled, "Harbor", "Door", 3, reversible=True)

        removed = author_room_walkbox_gate(toggled, "Harbor", "Door", None)
        before = parse_document(toggled)
        after = parse_document(removed)
        harbor = before.rooms[0]
        self.assertEqual(after, replace(before, rooms=(
            replace(harbor, use_rules=tuple(
                replace(rule, unlock_walkbox=None, reversible_walkbox=False)
                if rule.target_id == "Door" else rule for rule in harbor.use_rules)),
            *before.rooms[1:])))
        self.assertEqual(room_walkbox_gate_form_values(removed, "Harbor", "Door"),
                         (("Door", "SideDoor"), "Door", None, False))
        self.assertEqual(room_walkbox_gate_form_values(removed, "Harbor", "SideDoor"),
                         (("Door", "SideDoor"), "SideDoor", 3, True))
        self.assertEqual(author_room_walkbox_gate(removed, "Harbor", "Door", 2,
                                                 reversible=True), toggled)
        source = scummc_room_source(after.rooms[0])
        self.assertNotIn("setBoxFlags([2]", source)
        self.assertIn("setBoxFlags([3],128);", source)
        self.assertIn("setBoxFlags([3],0);", source)
        self.assertIn("setObjectState(objA,2);", source)
        with self.assertRaises(ValueError):
            author_room_walkbox_gate(removed, "Harbor", "Door", None)
        with self.assertRaises(ValueError):
            author_room_walkbox_gate(toggled, "Harbor", "Door", None, reversible=True)
        with self.assertRaises(ValueError):
            author_room_walkbox_gate(toggled, "Harbor", "Key", None)

    def test_r09_two_independent_reversible_gates_survive_model_story_and_export(self):
        from adventure_studio.scumm_assets import UseRule
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        base = scrolling_fixture()
        door = next(h for h in base.hotspots if h.id == "Door")
        room = replace(
            base, demo_walk_to_x=None,
            hotspots=tuple(replace(h, exit_destination=None)
                           if h.id == "Door" else h for h in base.hotspots)
                     + (replace(door, id="SideDoor", x=520,
                                exit_destination=None),),
            use_rules=base.use_rules
                      + (UseRule("Key", "SideDoor", "The side door is unlocked.",
                                 open_target=True),),
        )
        raw = canonical_json(GameDocument("two_native_gates",
                                          (room, destination_fixture())))
        for index, corners in (
                (1, "0,70; 110,70; 110,150; 0,150"),
                (2, "110,70; 240,70; 240,108; 110,108"),
                (3, "110,112; 240,112; 240,150; 110,150"),
                (4, "240,70; 639,70; 639,150; 240,150")):
            raw = author_room_walkbox(raw, "Harbor", index, corners)
        raw = author_room_box_connections(raw, "Harbor",
                                           "1-2; 2-4; 1-3; 3-4")
        raw = author_room_walkbox_gate(raw, "Harbor", "Door", 2,
                                       reversible=True)
        raw = author_room_walkbox_gate(raw, "Harbor", "SideDoor", 3,
                                       reversible=True)
        saved = parse_document(raw).rooms[0]
        self.assertEqual([(r.target_id, r.unlock_walkbox, r.reversible_walkbox)
                          for r in saved.use_rules],
                         [("Door", 2, True), ("SideDoor", 3, True)])
        self.assertEqual(parse_document(canonical_json(parse_document(raw))).rooms[0],
                         saved)
        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        # Story owns its scene content: it must reject a second native gate
        # not represented by the source Story, instead of silently dropping it.
        with self.assertRaisesRegex(ValueError, "Story removed native walkbox gate target"):
            compose_story_project(story, raw)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            write_room_sources(saved, target)
            source = (target / "Harbor.scc").read_text(encoding="utf-8")
            for box in (2, 3):
                self.assertEqual(source.count(f"setBoxFlags([{box}],128);"), 2)
                self.assertEqual(source.count(f"setBoxFlags([{box}],0);"), 2)
            self.assertEqual(source.count("createBoxMatrix();"), 3)
            self.assertIn("getObjectState(Door)", source)
            self.assertIn("getObjectState(SideDoor)", source)
        with self.assertRaisesRegex(ValueError, "bereits einer anderen Tür"):
            author_room_walkbox_gate(raw, "Harbor", "SideDoor", 2,
                                     reversible=True)
        invalid = replace(saved, use_rules=(saved.use_rules[0],
                          replace(saved.use_rules[1], unlock_walkbox=2)))
        with self.assertRaisesRegex(ValueError, "distinct target box"):
            scummc_room_source(invalid)

    def test_r09_two_story_room_gates_are_independently_authored_and_exported(self):
        from adventure_studio.studio_sequences import author_room_walkbox_gate

        story = (Path(__file__).resolve().parents[1] / "examples" /
                 "mini_story_chain.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        for room_name, door_name in (("Harbor", "Door"), ("Cellar", "Door2")):
            for index, corners in (
                    (1, "0,70; 110,70; 110,150; 0,150"),
                    (2, "110,70; 240,70; 240,108; 110,108"),
                    (3, "110,112; 240,112; 240,150; 110,150"),
                    (4, "240,70; 639,70; 639,150; 240,150")):
                raw = author_room_walkbox(raw, room_name, index, corners)
            raw = author_room_box_connections(
                raw, room_name, "1-2; 2-4; 1-3; 3-4")
            raw = author_room_walkbox_gate(raw, room_name, door_name, 2,
                                           reversible=True)
        composed = parse_document(compose_story_project(story, raw))
        self.assertEqual(
            [(r.name, rule.target_id, rule.unlock_walkbox, rule.reversible_walkbox)
             for r in composed.rooms for rule in r.use_rules if rule.unlock_walkbox],
            [("Harbor", "Door", 2, True), ("Cellar", "Door2", 2, True)])
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for room in composed.rooms[:2]:
                write_room_sources(room, target)
                source = (target / f"{room.name}.scc").read_text(encoding="utf-8")
                self.assertEqual(source.count("setBoxFlags([2],128);"), 2)
                self.assertEqual(source.count("setBoxFlags([2],0);"), 2)
                self.assertEqual(source.count("createBoxMatrix();"), 2)
                self.assertIn(f"getObjectState({'Door' if room.name == 'Harbor' else 'Door2'})",
                              source)

    def test_legacy_json_omits_new_optional_fields(self):
        room = scrolling_fixture()
        json_text = canonical_json(GameDocument("legacy", (room, destination_fixture())))
        self.assertNotIn('"zplanes"', json_text)
        self.assertNotIn('"walkboxes"', json_text)
        self.assertEqual(parse_document(json_text).rooms[0], room)

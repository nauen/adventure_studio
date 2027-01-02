from dataclasses import replace
import unittest

from adventure_studio.scumm_project import canonical_json, parse_document
from test_studio_room_palette_cycles import source


class PaintedPaletteCycleTest(unittest.TestCase):
    def test_scoped_palette_cycle_preserves_the_unselected_pixels(self):
        from adventure_studio.studio_painted_palette_cycle import prepare_painted_cycle, apply_painted_cycle
        raw = source()
        doc = parse_document(raw)
        room = doc.rooms[0]
        width, height = room.geometry.room_width, room.geometry.room_height
        # Place two painted colors in two separate patches sharing their palette indices.
        pixels = bytearray(room.pixels)
        for y in range(10, 15):
            for x in range(10, 20):
                pixels[y * width + x] = 9 + x % 2
                pixels[y * width + x + 30] = 9 + x % 2
        room = replace(room, pixels=bytes(pixels))
        raw = canonical_json(replace(doc, rooms=(room, *doc.rooms[1:])))
        points = ((10, 10), (19, 10), (19, 14), (10, 14))
        value = prepare_painted_cycle(raw, room.name, points, (10, 10), 255, 0, 'PaintedWater', 8)
        changed = parse_document(value.project).rooms[0]
        self.assertEqual(value.selected_count, 50)
        self.assertEqual(changed.hotspots, room.hotspots)
        self.assertEqual(changed.walkboxes, room.walkboxes)
        self.assertEqual(changed.geometry, room.geometry)
        self.assertEqual(changed.pixels[10 * width + 40:10 * width + 50], room.pixels[10 * width + 40:10 * width + 50])
        self.assertEqual(value.before.getpixel((40, 10)), value.after.getpixel((40, 10)))
        for i, (before, after) in enumerate(zip(value.before.getdata(), value.after.getdata())):
            if not (10 <= i % width <= 19 and 10 <= i // width <= 14):
                self.assertEqual(before, after)
        self.assertNotEqual(value.before.getpixel((10, 10)), value.after.getpixel((10, 10)))
        self.assertEqual(apply_painted_cycle(raw, room.name, points, (10, 10), 255, 0, 'PaintedWater', 8, value.ticket), value.project)
        with self.assertRaisesRegex(ValueError, 'erneut'):
            apply_painted_cycle(raw, room.name, points, (10, 10), 200, 0, 'PaintedWater', 8, value.ticket)


    def test_extend_existing_preserves_ramp_direction_speed_and_existing_phases(self):
        from adventure_studio.studio_painted_palette_cycle import prepare_painted_cycle, apply_painted_cycle
        raw = source()
        doc = parse_document(raw)
        room = doc.rooms[0]
        width = room.geometry.room_width
        pixels = bytearray(room.pixels)
        for y in range(10, 15):
            for x in range(10, 20):
                pixels[y * width + x] = 9 + x % 2
                pixels[y * width + x + 30] = 9 + x % 2
        room = replace(room, pixels=bytes(pixels))
        raw = canonical_json(replace(doc, rooms=(room, *doc.rooms[1:])))
        first = prepare_painted_cycle(raw, room.name, ((10,10),(19,10),(19,14),(10,14)), (10,10),
                                      255, 0, 'PaintedWater', 8, 8)
        prior = parse_document(first.project).rooms[0]
        points = ((10,10),(49,10),(49,14),(10,14))
        extended = prepare_painted_cycle(first.project, room.name, points, (40,10),
                                         255, 0, 'PaintedWater', 8, extend_name='PaintedWater')
        after = parse_document(extended.project).rooms[0]
        self.assertEqual(extended.selected_count, 150)
        self.assertEqual(prior.palette, after.palette)
        self.assertEqual(prior.palette_cycles, after.palette_cycles)
        self.assertEqual(prior.pixels[10*width+10:10*width+20], after.pixels[10*width+10:10*width+20])
        self.assertTrue(all(extended.first <= after.pixels[y*width+x] <= extended.last
                            for y in range(10,15) for x in range(40,50)))
        self.assertEqual(apply_painted_cycle(first.project, room.name, points, (40,10), 255, 0,
                                            'PaintedWater', 8, extended.ticket, extend_name='PaintedWater'), extended.project)
        with self.assertRaisesRegex(ValueError, 'erneut'):
            apply_painted_cycle(first.project, room.name, points, (40,10), 255, 0,
                                'PaintedWater', 8, extended.ticket)

    def test_approved_story_image_updates_only_reviewed_asset_reference(self):
        from pathlib import Path
        from adventure_studio.studio_scene_asset import bind_scene_image, approve_scene_image_edit
        from adventure_studio.story_document import parse_story_document
        from adventure_studio.studio_painted_palette_cycle import prepare_painted_cycle
        story_raw = (Path(__file__).resolve().parents[1] / 'examples' / 'mini_story.json').read_text()
        raw = source()
        doc = parse_document(raw)
        room = doc.rooms[0]
        width = room.geometry.room_width
        pixels = bytearray(room.pixels)
        for y in range(10,15):
            for x in range(10,20):
                pixels[y*width+x] = 9 + x % 2
        room = replace(room, pixels=bytes(pixels), authored_background=True)
        other = replace(doc.rooms[1], authored_background=True)
        raw = canonical_json(replace(doc, rooms=(room, other)))
        story = bind_scene_image(story_raw, raw, room.name, b'original', 'Story original one')
        story = bind_scene_image(story, raw, other.name, b'other original', 'Story original two')
        earlier = parse_story_document(story)
        preview = prepare_painted_cycle(raw, room.name, ((10,10),(19,10),(19,14),(10,14)), (10,10),
                                        255, 0, 'PaintedWater', 8)
        updated = parse_story_document(approve_scene_image_edit(story, raw, preview.project, room.name))
        self.assertNotEqual(updated.assets[0].digest, earlier.assets[0].digest)
        self.assertEqual(updated.assets[0].source_id, earlier.assets[0].source_id)
        self.assertEqual(updated.assets[1], earlier.assets[1])
        self.assertEqual(replace(updated, assets=earlier.assets), earlier)
        tampered = parse_document(preview.project)
        tampered = canonical_json(replace(tampered, rooms=(tampered.rooms[0], replace(tampered.rooms[1], authored_background=False))))
        with self.assertRaisesRegex(ValueError, 'zusätzliche'):
            approve_scene_image_edit(story, raw, tampered, room.name)
        with self.assertRaisesRegex(ValueError, 'freigegebene'):
            approve_scene_image_edit(story, preview.project, preview.project, room.name)

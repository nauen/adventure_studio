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

from dataclasses import replace
import unittest

from adventure_studio.palette_animation import PaletteCycle
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import (
    canonical_json, parse_document,
)
from adventure_studio.studio_room_palette_cycles import (
    author_palette_cycle, palette_index_overview, preview_palette_cycle, remove_palette_cycle,
)
from adventure_studio.palette_demo import add_water_cycle
import test_palette_demo


def source():
    document = add_water_cycle(test_palette_demo.PaletteDemoTests.game())
    room = document.rooms[0]
    return canonical_json(replace(document, rooms=(replace(room, palette_cycles=()), *document.rooms[1:])))


class RoomPaletteCycleAuthoringTest(unittest.TestCase):
    def test_roundtrip_compiler_fields_and_reverse(self):
        raw = source()
        initial = parse_document(raw).rooms[0]
        updated = author_palette_cycle(raw, initial.name, "", "WaterTest",
                                       9, 12, 8, True)
        after = parse_document(updated).rooms[0]
        self.assertEqual(after, replace(initial, palette_cycles=(PaletteCycle("WaterTest", 9, 12, 8, True),)))
        self.assertIn("cycle WaterTest = {8,2,9,12};", scummc_room_source(after))
        self.assertEqual(remove_palette_cycle(updated, initial.name, "WaterTest"), raw)

    def test_preview_rotates_exact_rgb_while_protected_index_stays_and_project_is_unchanged(self):
        raw = source()
        room = parse_document(raw).rooms[0]
        value = preview_palette_cycle(raw, room.name, "", "WaterTest", 9, 12, 8, False, 8)
        row = palette_index_overview(raw, room.name)
        self.assertEqual(row[0][-1], "geschützt")
        self.assertEqual(parse_document(raw).rooms[0].palette_cycles, ())
        for index in (0, 9, 12):
            position = room.pixels.index(index)
            xy = (position % room.geometry.room_width, position // room.geometry.room_width)
            self.assertEqual(value.original.getpixel(xy), room.palette[index])
            self.assertEqual(value.progressed.getpixel(xy), room.palette[{0: 0, 9: 12, 12: 11}[index]])

    def test_invalid_or_stale_edits_are_rejected(self):
        raw = source()
        room = parse_document(raw).rooms[0]
        with self.assertRaisesRegex(ValueError, "Index 0"):
            author_palette_cycle(raw, room.name, "", "Collision", 0, 2, 8, False)
        with self.assertRaisesRegex(ValueError, "nicht mehr"):
            remove_palette_cycle(raw, room.name, "Gone")
        with self.assertRaisesRegex(ValueError, "16384"):
            author_palette_cycle(raw, room.name, "", "TooSlow", 9, 12, 16385, False)

    def test_preview_uses_the_same_integer_division_as_the_native_game(self):
        raw = source()
        room = parse_document(raw).rooms[0]
        almost = preview_palette_cycle(raw, room.name, "", "Slow", 9, 12, 10000, False, 12000)
        actual = preview_palette_cycle(raw, room.name, "", "Slow", 9, 12, 10000, False, 16384)
        self.assertIn("Natives Intervall: 16384 Ticks", almost.summary)
        self.assertEqual(almost.original.tobytes(), almost.progressed.tobytes())
        self.assertNotEqual(actual.original.tobytes(), actual.progressed.tobytes())

"""Resolve authored COST slots from the same packed frames that are exported."""

from dataclasses import replace
import unittest

from adventure_studio.scumm_actor_palette_mapping import (
    ActorPaletteStep, costume_palette_slot_map, resolve_actor_palette_operands,
)
from adventure_studio.scumm_costume_probe import gesture_fixture


class ActorPaletteMappingTest(unittest.TestCase):
    def test_packed_duplicate_colors_share_one_operational_slot(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=3, height=1, pixels=b"\0\1\2")
        original = replace(cost, frames=(frame,))
        packed = replace(original, frames=(replace(frame, pixels=b"\0\5\5"),))
        self.assertEqual(costume_palette_slot_map(original, packed), {1: 5, 2: 5})
        room = ((0, 0, 0), (200, 55, 60), (4, 5, 6))
        self.assertEqual(resolve_actor_palette_operands(
            ActorPaletteStep("Technikerin", 1, 1), original, packed, room, room), (5, 1))
        self.assertEqual(resolve_actor_palette_operands(
            ActorPaletteStep("Technikerin", 2, None), original, packed, room, room), (5, 255))

    def test_stale_indices_and_unsafe_255_do_not_silently_change_the_actor(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=2, height=1, pixels=b"\0\1")
        original = replace(cost, frames=(frame,))
        with self.assertRaisesRegex(ValueError, "verschwunden|ungenutzt"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 2, None),
                                           original, original, ((0, 0, 0),), ((0, 0, 0),))
        with self.assertRaisesRegex(ValueError, "überschrieben"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 0),
                                           original, original, ((1, 2, 3),), ((3, 2, 1),))
        with self.assertRaisesRegex(ValueError, "255"):
            ActorPaletteStep("NPC", 1, 255)
        with self.assertRaisesRegex(ValueError, "Frame"):
            costume_palette_slot_map(original, replace(original, frames=()))

    def test_room_color_inside_costume_bank_is_valid_if_the_export_preserves_it(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=2, height=1, pixels=b"\0\1")
        original = replace(cost, frames=(frame,))
        allowed = tuple((index, index, 0) for index in range(32))
        self.assertEqual(resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 21),
                         original, original, allowed, allowed), (1, 21))
        with self.assertRaisesRegex(ValueError, "nicht vorhanden"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 40),
                                           original, original, allowed, allowed)

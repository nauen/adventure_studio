import unittest

from adventure_studio.scumm_room_palette_actions import (
    RoomColor, RoomLight, apply_palette_action, palette_action_scummc,
)


class RoomPaletteActionContractTest(unittest.TestCase):
    def test_scummc_order_matches_native_opcode(self):
        self.assertEqual(palette_action_scummc(RoomColor(6, 12, 34, 56)),
                         "setRoomColor(12,34,56,6);")
        self.assertEqual(palette_action_scummc(RoomLight(3, 5, 120, 120, 120)),
                         "setRoomIntensity(120,3,5);")
        self.assertEqual(palette_action_scummc(RoomLight(6, 6, 128, 64, 255)),
                         "setRoomRGBIntensity(128,64,255,6,6);")

    def test_tinted_range_uses_source_not_a_previous_palette_replacement(self):
        original = ((70, 130, 190), (120, 70, 180), (220, 121, 13))
        color = apply_palette_action(original, original, RoomColor(1, 200, 30, 250))
        self.assertEqual(color[1], (200, 30, 250))
        tinted = apply_palette_action(original, color, RoomLight(1, 1, 128, 64, 255))
        self.assertEqual(tinted[:3], (original[0], (60, 17, 180), original[2]))
        restored = apply_palette_action(original, tinted, RoomLight(1, 1, 255, 255, 255))
        self.assertEqual(restored[:3], original)

    def test_native_overscale_saturates_per_channel_instead_of_truncating_the_factor(self):
        original = ((125, 140, 180),)
        tint = apply_palette_action(original, original, RoomLight(0, 0, 510, 510, 510))
        self.assertEqual(tint[0], (250, 252, 252))
        changed = apply_palette_action(original, tint, RoomColor(255, 255, 0, 4))
        self.assertEqual(changed[-1], (255, 0, 4))

    def test_rejects_reversed_room_ranges(self):
        with self.assertRaisesRegex(ValueError, "nicht vor"):
            RoomLight(15, 14, 255, 255, 255)
        with self.assertRaisesRegex(ValueError, "255"):
            RoomColor(256, 255, 0, 0)

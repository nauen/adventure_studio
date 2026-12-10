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

    def test_transfers_copy_live_rgb_and_swap_exactly_the_addressed_slots(self):
        from adventure_studio.scumm_room_palette_actions import RoomPaletteTransfer

        base = ((1, 2, 3), (10, 20, 30), (41, 52, 63), (71, 82, 93))
        active = apply_palette_action(base, base, RoomColor(1, 140, 27, 249))
        copy = RoomPaletteTransfer("copy", 1, 3)
        swap = RoomPaletteTransfer("swap", 2, 3)
        copied = apply_palette_action(base, active, copy)
        self.assertEqual(palette_action_scummc(copy), "copyColor(1,3);")
        self.assertEqual(palette_action_scummc(swap), "swapColors(2,3);")
        self.assertEqual(copied[:4], (base[0], (140, 27, 249), base[2], (140, 27, 249)))
        swapped = apply_palette_action(base, copied, swap)
        self.assertEqual(swapped[:4], (base[0], (140, 27, 249), (140, 27, 249), base[2]))
        self.assertEqual(apply_palette_action(base, swapped, RoomPaletteTransfer("swap", 255, 255)), swapped)
        with self.assertRaisesRegex(ValueError, "255"):
            RoomPaletteTransfer("copy", 0, 256)

    def test_rejects_reversed_room_ranges(self):
        with self.assertRaisesRegex(ValueError, "nicht vor"):
            RoomLight(15, 14, 255, 255, 255)
        with self.assertRaisesRegex(ValueError, "255"):
            RoomColor(256, 255, 0, 0)


class RoomPaletteInteractionContractTest(unittest.TestCase):
    def test_round_trip_and_ordered_native_commands_in_ordinary_and_skip_paths(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import (
            DelayStep, GameDocument, InteractionSequence, canonical_json, export_document, parse_document,
        )

        actions = (RoomColor(6, 200, 30, 250), DelayStep(1), RoomLight(6, 7, 128, 64, 255),
                   DelayStep(2), RoomLight(7, 8, 128, 128, 128), RoomColor(8, 32, 99, 123))
        ordinary = InteractionSequence("Harbor", "Key", "Close", actions)
        skippable = InteractionSequence("Harbor", "Key", "Close", actions, skippable=True)
        for sequence in (ordinary, skippable):
            with self.subTest(skippable=sequence.skippable), TemporaryDirectory() as temporary:
                game = GameDocument("HarborAdventure", (scrolling_fixture(), destination_fixture()),
                                    interaction_sequences=(sequence,))
                loaded = parse_document(canonical_json(game))
                self.assertEqual(loaded, game)
                self.assertEqual(canonical_json(loaded), canonical_json(game))
                export_document(loaded, Path(temporary))
                source = inject_interaction_sequences(
                    (Path(temporary) / "Harbor.scc").read_text(), "Harbor",
                    loaded.interaction_sequences, loaded.actors, loaded.costumes, room_asset=loaded.rooms[0],
                )
                normal, _, override = source.partition("} override {")
                native_actions = tuple(palette_action_scummc(action) for action in actions
                                       if isinstance(action, (RoomColor, RoomLight)))
                self.assertEqual(sorted(normal.index(action) for action in native_actions),
                                 [normal.index(action) for action in native_actions])
                if sequence.skippable:
                    self.assertEqual(sorted(override.index(action) for action in native_actions),
                                     [override.index(action) for action in native_actions])
                    self.assertNotIn("delaySeconds(", override)
                else:
                    self.assertEqual(override, "")

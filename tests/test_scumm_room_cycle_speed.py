"""Named room cycle control uses the same slot order as the native CYCL table."""
import unittest

from adventure_studio.palette_animation import PaletteCycle
from adventure_studio.scumm_room_cycle_speed import RoomCycleSpeed, cycle_speed_scummc, native_cycle_ticks


class NativeRoomCycleSpeedTests(unittest.TestCase):
    def setUp(self):
        self.water = PaletteCycle("Wasser", 18, 21, 8)
        self.light = PaletteCycle("Licht", 30, 32, 9)

    def test_exact_native_ticks_and_pause(self):
        self.assertEqual([native_cycle_ticks(b) for b in (0, 1, 4, 27, 215, 216, 32767)],
                         [0, 215, 53, 7, 1, 0, 0])
        for bad in (-1, 32768, 1.5, True):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                RoomCycleSpeed("Wasser", bad)

    def test_the_same_name_tracks_the_actual_slot_not_an_editor_index(self):
        stop = RoomCycleSpeed("Wasser", 0)
        self.assertEqual(cycle_speed_scummc(stop, (self.water, self.light)), "setRoomCycleDelay(1,0);")
        self.assertEqual(cycle_speed_scummc(stop, (self.light, self.water)), "setRoomCycleDelay(2,0);")
        self.assertEqual(cycle_speed_scummc(RoomCycleSpeed("Licht", 27), (self.water, self.light)),
                         "setRoomCycleDelay(2,27);")
        with self.assertRaisesRegex(ValueError, "Wasser"):
            cycle_speed_scummc(stop, (self.light,))

    def test_last_of_sixteen_native_slots_and_missing_name(self):
        cycles = tuple(PaletteCycle(f"C{i}", i*2, i*2+1, 8) for i in range(16))
        self.assertEqual(cycle_speed_scummc(RoomCycleSpeed("C15", 1), cycles), "setRoomCycleDelay(16,1);")
        with self.assertRaises(ValueError):
            RoomCycleSpeed("", 1)


class IntegratedCycleSpeedTests(unittest.TestCase):
    def setUp(self):
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_room_palette_cycles import author_palette_cycle
        from test_palette_demo import PaletteDemoTests
        self.raw = author_palette_cycle(canonical_json(PaletteDemoTests.game()),
                                        "Harbor", "", "Water", 6, 7, 8, False)

    def test_roundtrip_compiler_skip_and_rename_keep_the_same_room_binding(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_room_palette_cycles import author_palette_cycle, remove_palette_cycle
        from adventure_studio.studio_sequences import (
            append_sequence_step, sequence_step_fields, set_sequence_skippable,
        )

        def add(raw, kind, value, target=None):
            return append_sequence_step(raw, "Harbor", "Door", "Pull", kind,
                                        None, None, "cycle:" + target if target else None, value)

        with self.assertRaisesRegex(ValueError, "Missing"):
            add(self.raw, "Farbzyklus steuern", 0, "Missing")
        raw = add(self.raw, "Farbzyklus steuern", 0, "Water")
        raw = add(raw, "Warten", 3)
        raw = add(raw, "Farbzyklus steuern", 27, "Water")
        raw = set_sequence_skippable(raw, "Harbor|Door|Pull", True)
        with self.assertRaisesRegex(ValueError, "Interaktion"):
            remove_palette_cycle(raw, "Harbor", "Water")
        renamed = author_palette_cycle(raw, "Harbor", "Water", "Waves", 6, 7, 8, False)
        loaded = parse_document(renamed)
        self.assertEqual(loaded.interaction_sequences[0].steps[0], RoomCycleSpeed("Waves", 0))
        self.assertEqual(loaded.interaction_sequences[0].steps[-1], RoomCycleSpeed("Waves", 27))
        self.assertEqual(sequence_step_fields(renamed, "Harbor|Door|Pull", 2)[:5],
                         ("Farbzyklus steuern", None, None, "cycle:Waves", 27))
        harbor = loaded.rooms[0]
        script = inject_interaction_sequences(scummc_room_source(harbor), harbor.name,
                                              loaded.interaction_sequences, (), (), room_asset=harbor)
        body, _, override = script.partition("} override {")
        self.assertLess(body.index("setRoomCycleDelay(1,0)"), body.index("delaySeconds(3)"))
        self.assertLess(body.index("delaySeconds(3)"), body.index("setRoomCycleDelay(1,27)"))
        self.assertIn("setRoomCycleDelay(1,27)", override)
        self.assertNotIn("setRoomCycleDelay(1,0)", override)
        self.assertNotIn("delaySeconds(3)", override)

    def test_combining_story_again_preserves_a_compatible_cycle_without_locking_the_backdrop(self):
        from pathlib import Path
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_sequences import compose_story_project
        path = Path(__file__).resolve().parents[1] / "examples" / "mini_story.json"
        result = parse_document(compose_story_project(path.read_text(encoding="utf-8"), self.raw))
        self.assertEqual(result.rooms[0].palette_cycles, (PaletteCycle("Water", 6, 7, 8),))
        self.assertFalse(result.rooms[0].authored_background)

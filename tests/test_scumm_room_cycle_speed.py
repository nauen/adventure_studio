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

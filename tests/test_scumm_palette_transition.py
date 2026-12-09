from unittest import TestCase

from adventure_studio.scumm_palette_transition import RoomPaletteTransition, palette_transition_frames
from adventure_studio.scumm_room_palette_sets import RoomPaletteSet


class NativePaletteTransition(TestCase):
    def test_selects_existing_palette_and_uses_exclusive_end(self):
        target = RoomPaletteSet("Abend", ((2, (45, 210, 115)),))
        step = RoomPaletteTransition("Abend", 2, 2, palette_transition_frames(2))
        self.assertEqual(step.scummc((target,)), "roomPalManipulate(1,2,3,60);")
        self.assertEqual(step.scummc((target,), settle=True), "roomPalManipulate(1,2,3,1);")
        self.assertEqual(step.seconds, 2)

    def test_spans_full_native_counter_without_a_signed_immediate_overflow(self):
        frames = palette_transition_frames(2184.5)
        self.assertEqual(frames, 65535)
        self.assertEqual(RoomPaletteTransition(None, 0, 254, frames).scummc(()),
                         "roomPalManipulate(0,0,255,32767 * 2 + 1);")
        self.assertEqual(palette_transition_frames(0.03), 1)
        with self.assertRaises(ValueError):
            palette_transition_frames(2184.52)
        with self.assertRaises(ValueError):
            RoomPaletteTransition(None, 0, 255, 60)

    def test_escape_settles_a_range_before_the_following_palette_write(self):
        target = RoomPaletteSet("Abend", ((8, (88, 99, 111)),))
        step = RoomPaletteTransition("Abend", 8, 10, 600)
        self.assertEqual(step.settle_commands((target,)),
                         ("roomPalManipulate(1,8,11,1);", "breakScript();"))

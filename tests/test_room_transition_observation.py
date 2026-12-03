"""Distinguish source obfuscation and destination dissolve from static frames."""
from PIL import Image
import unittest

from adventure_studio.scumm_room_transition_observation import (ROOM_BAND, room_transition_counts,
                                                                room_transition_phase)


class RoomTransitionFrameTests(unittest.TestCase):
    def test_partial_frames_classify_differently_in_each_direction(self):
        image = Image.new("RGB", (1024, 768), (123, 68, 180))
        x, y, _, _ = ROOM_BAND
        image.paste((82, 64, 57), (x, y, x + 20, y + 100))
        self.assertEqual(room_transition_counts(image), (2000, 0))
        self.assertEqual(room_transition_phase((2000, 0), 10000), "exit-partial")
        image.paste((65, 129, 189), (x + 25, y, x + 125, y + 130))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "entry-partial")
        image.paste((65, 129, 189), (x, y, x + 600, y + 155))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "arrived")
        self.assertEqual(room_transition_phase((10000, 0), 10000), "other")

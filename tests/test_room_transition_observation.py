"""Separate source, shared palette fill and actual destination drawing."""
import unittest
from PIL import Image

from adventure_studio.scumm_room_transition_observation import (
    HARBOR_DOCK_BAND, ROOM_BAND, harbor_dialogue_backdrop_settled, room_transition_counts, room_transition_phase,
)


class RoomTransitionFrameTests(unittest.TestCase):
    def test_fill_the_same_color_as_destination_sky_is_not_an_arrival(self):
        image = Image.new("RGB", (1024, 768), (123, 68, 180))
        x, y, _, _ = ROOM_BAND
        image.paste((82, 64, 57), (x, y, x + 20, y + 100))
        self.assertEqual(room_transition_counts(image), (2000, 0, 0))
        image.paste((65, 129, 189), (x + 25, y, x + 125, y + 130))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "exit-partial")
        image.paste((65, 129, 189), (200, 195, 824, 466))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "other")
        x, y, _, _ = HARBOR_DOCK_BAND
        image.paste((32, 76, 106), (x, y, x + 100, y + 60))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "entry-partial")
        image.paste((32, 76, 106), (x, y, x + 600, y + 102))
        self.assertEqual(room_transition_phase(room_transition_counts(image), 10000), "arrived")

    def test_caption_baseline_rejects_a_partly_drawn_lighthouse(self):
        image = Image.new("RGB", (1024, 768), (65, 129, 189))
        image.paste((213, 210, 197), (260, 275, 300, 330))
        partial = image.copy()
        partial.paste((65, 129, 189), (260, 275, 290, 330))
        self.assertFalse(harbor_dialogue_backdrop_settled(partial, image))
        self.assertTrue(harbor_dialogue_backdrop_settled(image.copy(), image))

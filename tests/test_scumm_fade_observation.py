"""Positive and negative controls for measured stock ScummVM transitions."""
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_fade_observation import fade_phase, fade_sample


class FadeObservationTests(unittest.TestCase):
    def setUp(self):
        self.baseline = Image.new("RGB", (160, 100), (85, 100, 160))
        self.areas = ((10, 10, 50, 40), (100, 10, 140, 40))

    def phase(self, frame):
        return fade_phase(fade_sample(self.baseline, frame, self.areas))

    def test_partial_black_and_restored_frames_are_distinct(self):
        frame = self.baseline.copy()
        draw = ImageDraw.Draw(frame)
        draw.rectangle((0, 0, 80, 60), fill=(0, 0, 0))
        self.assertEqual(self.phase(frame), "partial")
        image = Image.new("RGB", frame.size)
        self.assertEqual(self.phase(image), "black")
        self.assertEqual(self.phase(self.baseline), "clear")

    def test_moving_sprite_or_a_different_room_cannot_prove_a_fade(self):
        frame = self.baseline.copy()
        ImageDraw.Draw(frame).rectangle((23, 24, 27, 38), fill=(0, 0, 0))
        self.assertEqual(self.phase(frame), "clear")
        self.assertEqual(self.phase(Image.new("RGB", frame.size, (35, 185, 240))), "unrelated")

    def test_a_black_starting_region_is_not_evidence(self):
        black = Image.new("RGB", self.baseline.size)
        with self.assertRaisesRegex(ValueError, "clearly lit"):
            fade_sample(black, self.baseline, self.areas)

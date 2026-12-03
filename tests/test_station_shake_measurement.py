"""Measure the shared background seam, not an isolated moving sprite."""
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_station_probe import shake_wall_edge


class StationShakeMeasurementTests(unittest.TestCase):
    def test_detects_consistent_wall_shift(self):
        for edge in (204, 214, 224):
            image = Image.new("RGB", (1024, 768))
            draw = ImageDraw.Draw(image)
            draw.rectangle((192, edge - 25, 830, edge - 1), fill=(39, 49, 62))
            draw.rectangle((192, edge, 830, edge + 40), fill=(90, 90, 105))
            draw.rectangle((239, 215, 260, 250), fill=(70, 90, 50))
            self.assertEqual(shake_wall_edge(image), edge)

    def test_rejects_an_isolated_color_transition(self):
        image = Image.new("RGB", (1024, 768))
        draw = ImageDraw.Draw(image)
        draw.rectangle((225, 190, 235, 213), fill=(39, 49, 62))
        draw.rectangle((225, 214, 235, 250), fill=(90, 90, 105))
        self.assertIsNone(shake_wall_edge(image))

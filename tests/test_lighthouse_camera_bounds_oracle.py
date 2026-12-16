"""The walking witness and background witness must be independent."""
from unittest import TestCase

from PIL import Image, ImageDraw

from lighthouse_camera_bounds_oracle import bounded_target, harbor_composition


class LighthouseCompositionMeasurement(TestCase):
    class FixedCamera:
        def __init__(self, value):
            self.value = value

        def read(self, _):
            return self.value

    def test_same_camera_with_two_distinct_player_world_centers(self):
        for screen_x, expected_world in [(44, 268), (212, 436)]:
            frame = Image.new("RGB", (1024, 768), (25, 68, 96))
            x = 192 + screen_x * 2
            ImageDraw.Draw(frame).rectangle((x - 5, 410, x + 5, 419), fill=(0, 0, 0))
            self.assertEqual(harbor_composition(self.FixedCamera(384), frame), (384, expected_world))

    def test_camera_without_ego_does_not_count_as_movement(self):
        frame = Image.new("RGB", (1024, 768), (25, 68, 96))
        frame.putpixel((200, 400), (0, 0, 0))
        self.assertEqual(harbor_composition(self.FixedCamera(224), frame), (224, None))
        self.assertIsNone(harbor_composition(self.FixedCamera(None), frame))

    def test_world_waypoints_fit_view_before_final_click(self):
        self.assertEqual(bounded_target(224, 432), (369, 802))
        self.assertEqual(bounded_target(384, 432), (432, 608))
        self.assertEqual(bounded_target(384, 128), (239, 222))
        self.assertEqual(bounded_target(224, 128), (128, 320))

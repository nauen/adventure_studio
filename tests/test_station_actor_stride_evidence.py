import unittest

from PIL import Image, ImageDraw

from station_actor_stride_evidence import BOOT, pose_at_center


class PilotPoseEvidenceTest(unittest.TestCase):
    def test_native_footprints_are_classified_relative_to_the_figure(self):
        for center in ((100, 100), (160, 145)):
            x, y = center
            for stride in (False, True):
                frame = Image.new("RGB", (240, 240), (90, 88, 106))
                draw = ImageDraw.Draw(frame)
                if stride:
                    draw.rectangle((x+4, y+12, x+15, y+23), fill=BOOT)
                    draw.rectangle((x-24, y+16, x-13, y+27), fill=BOOT)
                else:
                    draw.rectangle((x-18, y+16, x-7, y+27), fill=BOOT)
                    draw.rectangle((x-2, y+16, x+9, y+27), fill=BOOT)
                self.assertEqual(pose_at_center(frame, center), "Stride" if stride else "Pose0")
                draw.rectangle((x-24, y+25, x+26, y+28), fill=(90, 88, 106))
                self.assertIsNone(pose_at_center(frame, center))

    def test_edge_or_empty_picture_is_not_an_animation_sample(self):
        frame = Image.new("RGB", (240, 240), (90, 88, 106))
        self.assertIsNone(pose_at_center(frame, (120, 120)))
        self.assertIsNone(pose_at_center(frame, (12, 120)))

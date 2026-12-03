"""Small perspective-scaled silhouettes still give an exact settled position."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from adventure_studio.scumm_dialogue_probe import _fixed_room_ego_position, _workshop_exchange_pose


class WorkshopPerspectiveSamplingTests(unittest.TestCase):
    def test_small_actor_is_detected_without_using_remote_scenery(self):
        image = Image.new("RGB", (1024, 768), (120, 70, 180))
        image.paste((12, 12, 12), (348, 335, 352, 354))  # 76 matching pixels at x≈79, y≈85
        image.paste((12, 12, 12), (440, 350, 452, 365))  # unrelated pixels outside sample column
        with TemporaryDirectory() as work:
            path = Path(work) / "workshop.png"
            image.save(path)
            self.assertEqual(_workshop_exchange_pose(path, 80), (76, 78.75, 84.5))
            self.assertEqual(_workshop_exchange_pose(path, 40), (0, None, None))
            self.assertNotEqual(_fixed_room_ego_position(path), (78.75, 84.5))


    def test_machine_actor_location_ignores_floor_redraw_below_the_walk_lane(self):
        image = Image.new("RGB", (1024, 768), (80, 95, 115))
        image.paste((12, 12, 12), (298, 362, 318, 386))
        image.paste((12, 12, 12), (306, 456, 491, 470))
        with TemporaryDirectory() as work:
            path = Path(work) / "machine.png"
            image.save(path)
            self.assertEqual(_fixed_room_ego_position(path, bottom=456), (57.75, 100.5))
            self.assertNotEqual(_fixed_room_ego_position(path), (57.75, 100.5))

import unittest

from PIL import Image, ImageDraw

from station_runtime_costume_oracle import BLUE, ORANGE, verify_costume_transition


def frame(color=ORANGE, *, robot=BLUE):
    image = Image.new("RGB", (1024, 768), (80, 105, 125))
    draw = ImageDraw.Draw(image)
    draw.rectangle((236, 312, 275, 343), color)
    draw.rectangle((748, 407, 787, 438), robot)
    return image


class TestStationRuntimeCostumeOracle(unittest.TestCase):
    def test_change_stays_visible_until_next_input(self):
        verify_costume_transition(frame(), frame(BLUE), frame(BLUE), frame())

    def test_rejects_missed_change_flash_and_disappearing_actor(self):
        for changed, settled in ((ORANGE, ORANGE), (BLUE, ORANGE),
                                  ((80, 105, 125), BLUE)):
            with self.subTest(changed=changed, settled=settled):
                with self.assertRaisesRegex(AssertionError, "technician"):
                    verify_costume_transition(frame(), frame(changed), frame(settled), frame())

    def test_rejects_change_to_the_wrong_actor(self):
        with self.assertRaisesRegex(AssertionError, "robot"):
            verify_costume_transition(frame(), frame(BLUE, robot=ORANGE), frame(BLUE), frame())

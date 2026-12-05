import unittest

from station_actor_motion_condition_oracle import verify_motion_condition


class StationActorMotionConditionTest(unittest.TestCase):
    def test_requires_native_motion_not_just_changed_marker(self):
        verify_motion_condition(((288, 48, 0), (170, 0, 48), (56, 48, 0)))
        with self.assertRaisesRegex(AssertionError, "mid-route"):
            verify_motion_condition(((288, 48, 0), (288, 0, 48), (56, 48, 0)))
        with self.assertRaisesRegex(AssertionError, "resolved interaction"):
            verify_motion_condition(((288, 48, 0), (170, 48, 48), (56, 48, 0)))

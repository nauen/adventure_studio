import unittest

from station_actor_position_condition_oracle import verify_condition_observations


class PositionConditionWitnessTest(unittest.TestCase):
    def test_inclusive_threshold_and_both_axis_witnesses(self):
        verify_condition_observations("x", 172, (((56, 120), 44, 0), ((172, 120), 0, 44),
                                              ((288, 120), 0, 44)))
        verify_condition_observations("y", 116, (((172, 85), 44, 0), ((172, 116), 0, 44),
                                              ((172, 135), 0, 44)))

    def test_marker_without_geometric_movement_or_two_markers_is_not_evidence(self):
        with self.assertRaisesRegex(AssertionError, "did not cross this axis"):
            verify_condition_observations("y", 116, (((56, 116), 44, 0), ((172, 116), 0, 44),
                                                  ((288, 116), 0, 44)))
        with self.assertRaisesRegex(AssertionError, "selected branch"):
            verify_condition_observations("y", 116, (((172, 85), 44, 0), ((172, 116), 44, 44),
                                                  ((172, 135), 0, 44)))

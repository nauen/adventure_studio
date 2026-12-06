"""Scoped acceptance data for native v6 proximity; no implementation claim."""
import unittest


def expected_proximity(left, right, threshold, scales=(255, 255), *, at_most=True):
    """Treat unavailable or unsafe native distances as not matching, in both modes."""
    divisor = sum(scales) // 2
    if left is None or right is None or divisor == 0:
        return None, False
    distance = max(abs(a - b) for a, b in zip(left, right)) * 255 // divisor
    return distance, distance <= threshold if at_most else distance >= threshold


class NativeProximityOracleTest(unittest.TestCase):
    def test_distance_boundary_not_euclidean(self):
        for x, expected in ((95, (63, True)), (96, (64, True)), (97, (65, False))):
            self.assertEqual(expected_proximity((32, 85), (x, 100), 64), expected)

    def test_live_actor_scale(self):
        self.assertEqual(expected_proximity((32, 85), (288, 135), 300), (256, True))
        self.assertEqual(expected_proximity((32, 85), (288, 135), 300, (255, 127)), (341, False))

    def test_unavailable_never_matches_and_zero_divisor_is_not_evaluated(self):
        for at_most in (True, False):
            self.assertEqual(expected_proximity((32, 85), None, 100, at_most=at_most), (None, False))
            self.assertEqual(expected_proximity((32, 85), (288, 135), 100, (0, 1),
                                                at_most=at_most), (None, False))

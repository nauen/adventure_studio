"""Unit checks for the future native test; no substitute for stock gameplay."""
import unittest

from station_named_score_observer import check_observations


class NamedScoreObserverTest(unittest.TestCase):
    def test_distinguishes_the_named_clock_and_nonblocking_completion(self):
        passing = check_observations(3.0, .35, .50)
        self.assertEqual(passing["named_beat_seconds"], 3.0)
        for timings in ((.9, .35, .50), (3.0, 3.05, .50), (3.0, .35, 3.05)):
            with self.subTest(timings=timings), self.assertRaises(AssertionError):
                check_observations(*timings)

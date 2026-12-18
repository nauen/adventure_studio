"""Contract tests with artificial frames; acceptance requires real native traces."""
import unittest

from check_station_timeline_trace import compare_takes


def sample(seconds, camera, pilot, signal):
    return {"seconds": seconds, "evacuation": {"camera": camera, "pilot_x": pilot, "signal_pixels": signal}}


def take(camera, pilot, duration):
    return [sample(0, 160, 106, 0), sample(2, camera, pilot, 280),
            sample(3, camera, pilot, 280), sample(2 + duration, camera, pilot, 280),
            sample(3 + duration, 160, 218, 0)]


class TimelineTraceContract(unittest.TestCase):
    def setUp(self):
        self.control = {"evacuation-normal": take(480, 504, 6), "evacuation-skipped": take(480, 504, 1.5)}
        self.edited = {"evacuation-normal": take(472, 496, 4), "evacuation-skipped": take(472, 496, 1.5)}

    def test_requires_shifted_world_position_and_shortened_holds(self):
        report = compare_takes(self.control, self.edited)
        self.assertEqual(report["edited_normal"]["pilot_x_observed"], 496)
        self.assertEqual(report["edited_escape"]["gesture_seconds"], 1.5)

    def test_unchanged_cut_cannot_pass_as_edited(self):
        with self.assertRaisesRegex(AssertionError, "continuous native gesture"):
            compare_takes(self.control, self.control)

    def test_skipped_cut_must_end_before_full_hold(self):
        self.edited["evacuation-skipped"] = self.edited["evacuation-normal"]
        with self.assertRaisesRegex(AssertionError, "did not cut short"):
            compare_takes(self.control, self.edited)


if __name__ == "__main__":
    unittest.main()

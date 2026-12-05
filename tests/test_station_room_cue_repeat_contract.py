"""Small oracle for the next stock check: no reentry, then a clean restart."""
import unittest


def verify_two_runs(first, second, *, seconds=3, tolerance=.45):
    # Times come from actual simultaneously lit/audible frames and actual
    # completion markers, not submitted mouse coordinates alone.
    if not first["start"] < first["repeat_input"] < first["finish"] < second["start"] < second["finish"]:
        raise ValueError("The live repeat input and both complete runs must be observed in order")
    for run in (first, second):
        elapsed = run["finish"] - run["start"]
        if abs(elapsed - seconds) > tolerance:
            raise ValueError("The warning was extended by a live repeat or did not restart normally")
        if run["completions"] != 1 or run["tail_audible"]:
            raise ValueError("A duplicate completion or stacked warning sound escaped cleanup")


class StationRoomCueRepeatContractTest(unittest.TestCase):
    first = {"start": 1.7, "repeat_input": 2.45, "finish": 4.7, "completions": 1, "tail_audible": False}
    second = {"start": 6.1, "finish": 9.1, "completions": 1, "tail_audible": False}

    def test_live_repeat_is_ignored_and_a_later_real_run_completes(self):
        verify_two_runs(self.first, self.second)

    def test_resetting_the_first_deadline_or_stacking_the_sound_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, "extended"):
            verify_two_runs({**self.first, "finish": 5.45}, self.second)
        with self.assertRaisesRegex(ValueError, "stacked"):
            verify_two_runs({**self.first, "tail_audible": True}, self.second)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify_two_runs(self.first, {**self.second, "completions": 2})

    def test_same_run_cannot_be_inferred_from_two_late_frames(self):
        with self.assertRaisesRegex(ValueError, "in order"):
            verify_two_runs(self.first, {**self.second, "start": 4.6})

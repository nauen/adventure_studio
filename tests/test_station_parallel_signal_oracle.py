"""Exercise the Station warning observer's evidence rules with known negatives."""
from dataclasses import replace
import unittest

from station_parallel_signal_oracle import Sample, verify_signal


class StationParallelSignalOracleTests(unittest.TestCase):
    natural = (Sample(-.25, False, False, False), Sample(.4, True, True, False),
               Sample(1.2, True, True, False), Sample(3.1, False, False, True),
               Sample(3.6, False, False, True))
    aborted = (Sample(-.25, False, False, False), Sample(.4, True, True, False),
               Sample(1.65, False, False, False), Sample(3.1, False, False, False),
               Sample(3.6, False, False, False))

    def test_natural_and_cancelled_routes_require_different_completion(self):
        verify_signal(self.natural, planned_seconds=3)
        verify_signal(self.aborted, planned_seconds=3, stopped_at=1.1)

    def test_actor_can_walk_to_status_panel_but_acknowledgement_is_bounded(self):
        verify_signal(self.aborted, planned_seconds=3, stop_requested_at=.65, stopped_at=1.1)
        for actual in (None, .6, 1.56):
            with self.subTest(actual=actual), self.assertRaisesRegex(ValueError, "acknowledge Stop"):
                verify_signal(self.aborted, planned_seconds=3, stop_requested_at=.65, stopped_at=actual)

    def test_hiding_the_light_does_not_count_as_stopping_audio(self):
        changed = (*self.aborted[:-1], replace(self.aborted[-1], warning_audible=True))
        with self.assertRaisesRegex(ValueError, "audio persisted"):
            verify_signal(changed, planned_seconds=3, stopped_at=1.1)

    def test_cancel_does_not_accept_a_late_hidden_side_effect(self):
        changed = (*self.aborted[:-1], replace(self.aborted[-1], routine_finished=True))
        with self.assertRaisesRegex(ValueError, "delayed completion"):
            verify_signal(changed, planned_seconds=3, stopped_at=1.1)

    def test_running_then_stopping_is_not_inferred_from_a_single_off_frame(self):
        with self.assertRaisesRegex(ValueError, "never observed running"):
            verify_signal((self.aborted[0], self.aborted[-1]), planned_seconds=3, stopped_at=1.1)
        with self.assertRaisesRegex(ValueError, "beyond the original deadline"):
            verify_signal(self.aborted[:3], planned_seconds=3, stopped_at=1.1)

    def test_dont_accept_early_natural_completion(self):
        changed = (*self.natural[:2], replace(self.natural[2], routine_finished=True), *self.natural[3:])
        with self.assertRaisesRegex(ValueError, "before the planned wait"):
            verify_signal(changed, planned_seconds=3)

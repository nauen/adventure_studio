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


class StationParallelSignalDepartureTests(unittest.TestCase):
    trace = (
        ("Service", Sample(-.25, False, False, False)),
        ("Service", Sample(.4, True, True, False)),
        ("Control", Sample(1.0, False, True, False)),
        ("Control", Sample(1.6, False, False, False)),
        ("Service", Sample(2.0, False, False, False)),
        ("Service", Sample(3.6, False, False, False)),
    )

    def verify_trace(self, trace):
        from station_parallel_signal_oracle import verify_room_departure

        verify_room_departure(trace, service="Service", next_room="Control", planned_seconds=3)

    def test_room_change_cleans_up_audio_and_leaves_no_delayed_effect_on_return(self):
        self.verify_trace(self.trace)

    def test_hiding_the_light_in_another_room_cannot_mask_still_playing_audio(self):
        trace = list(self.trace)
        trace[3] = "Control", replace(trace[3][1], warning_audible=True)
        with self.assertRaisesRegex(ValueError, "audio persisted"):
            self.verify_trace(trace)

    def test_room_ids_must_prove_real_departure_and_return(self):
        not_out = tuple(("Service", sample) for _, sample in self.trace)
        with self.assertRaisesRegex(ValueError, "destination was not reached"):
            self.verify_trace(not_out)
        not_back = (*self.trace[:4], *(("Control", sample) for _, sample in self.trace[4:]))
        with self.assertRaisesRegex(ValueError, "No visible return"):
            self.verify_trace(not_back)

    def test_return_after_old_deadline_still_must_not_show_late_completion(self):
        trace = list(self.trace)
        trace[-1] = "Service", replace(trace[-1][1], routine_finished=True)
        with self.assertRaisesRegex(ValueError, "delayed completion"):
            self.verify_trace(trace)

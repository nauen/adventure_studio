import unittest

from station_parallel_signal_oracle import Sample
from station_room_entry_oracle import verify_arrivals


class StationRoomEntryOracleTest(unittest.TestCase):
    def setUp(self):
        def row(room, t, active=False, finished=False):
            return room, Sample(t, active and room == "service", active, finished)
        self.trace = [
            row("control", 0), row("service", .10),
            row("service", .18, True), row("service", .90, True),
            row("control", 1.0, True), row("control", 1.55), row("control", 3.75),
            row("service", 4), row("service", 4.12, True), row("service", 5, True),
            row("service", 7.18, finished=True), row("service", 7.80, finished=True),
            row("reactor", 15), row("service", 17), row("service", 17.1, True),
            row("service", 18, True), row("service", 20.25, finished=True),
            row("service", 20.80, finished=True),
        ]

    def check_arrivals(self):
        verify_arrivals(self.trace, room="service", origins=("control", "control", "reactor"), delay=3)

    def test_abort_then_new_visit_from_other_room(self):
        self.check_arrivals()

    def test_light_can_lead_audio_by_a_few_native_frames(self):
        for index in (1, 7, 13):
            room, sample = self.trace[index]
            self.trace[index] = (room, Sample(sample.seconds, True, False, False))
        self.check_arrivals()

    def test_late_audio_after_room_exit_is_not_a_valid_restart(self):
        self.trace[5] = ("control", Sample(1.55, False, True, False))
        with self.assertRaisesRegex(ValueError, "continued after leaving"):
            self.check_arrivals()

    def test_waiting_without_switching_rooms_does_not_count_as_reentry(self):
        self.trace[12] = ("service", self.trace[12][1])
        with self.assertRaisesRegex(ValueError, "expected door arrivals"):
            self.check_arrivals()

    def test_delayed_second_trigger_does_not_count_as_arrival(self):
        self.trace[8] = ("service", Sample(4.12, False, False, False))
        with self.assertRaisesRegex(ValueError, "directly after entering"):
            self.check_arrivals()

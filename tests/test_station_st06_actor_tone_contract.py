"""Reject a fake timeline pass if the old movement or sound still plays."""
from math import pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from station_st06_actor_tone_contract import expected_extra_steps, prove_actor_shift, prove_replaced_tone
from station_st06_timeline_oracle import TARGET


class TimelineActorToneContractTest(unittest.TestCase):
    def test_reference_edit_keeps_last_move_and_end_persistent_fields(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        seq = next(s for s in parse_document(raw).interaction_sequences
                   if (s.room, s.hotspot_id, s.verb) == TARGET)
        updated = expected_extra_steps(seq, "AlternateEvacuationSignal")
        self.assertEqual(updated.steps[12:], seq.steps[12:])
        self.assertEqual(len(updated.steps), len(seq.steps))
        self.assertEqual([i for i, (a, b) in enumerate(zip(updated.steps, seq.steps)) if a != b],
                         [1, 3, 5, 7, 11])

    def test_requires_stable_actor_shift_not_a_camera_pan_alone(self):
        def trace(x, world):
            return [{"evacuation": {"camera": x, "pilot_x": world, "signal_pixels": 140}} for _ in range(8)]
        self.assertEqual(prove_actor_shift(trace(480, 504), trace(472, 500)), (504, 500))
        with self.assertRaisesRegex(AssertionError, "4px"):
            prove_actor_shift(trace(480, 504), trace(472, 504))

    def test_only_a_distinct_audible_new_tone_counts(self):
        rate = 8000
        def pulse(frequency):
            samples = [round(3000 * sin(2 * pi * frequency * i / rate)) for i in range(rate // 2)]
            return samples, [-a for a in samples]

        control, new = pulse(880), pulse(1250)
        self.assertGreater(prove_replaced_tone(control, new, rate)[1], 2000)
        for wrong in (control, pulse(0)):
            with self.assertRaisesRegex(AssertionError, "Replacement tone"):
                prove_replaced_tone(control, wrong, rate)

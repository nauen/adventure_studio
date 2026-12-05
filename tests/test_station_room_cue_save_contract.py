"""Model-independent failure cases for the active cue fresh-load witness."""
import unittest

from replay_station_room_cue_save import verify_loaded_trace


class StationRoomCueSaveContractTest(unittest.TestCase):
    active = dict(relative=0, lit=True, complete=False, status=False, pcm=0)
    natural = dict(relative=4, lit=False, complete=True, status=False, pcm=0)
    cancelled = dict(relative=4, lit=False, complete=False, status=True, pcm=0)

    def test_completion_and_acknowledgement_are_separate_native_outcomes(self):
        verify_loaded_trace((self.active, self.natural), cancelled=False)
        verify_loaded_trace((self.active, self.cancelled), cancelled=True)

    def test_fresh_load_requires_restored_script_not_just_previous_sprite(self):
        with self.assertRaisesRegex(ValueError, "saved cue script did not finish"):
            verify_loaded_trace((self.active, {**self.natural, "complete": False}), cancelled=False)
        with self.assertRaisesRegex(ValueError, "first restored Service"):
            verify_loaded_trace((self.natural,), cancelled=False)

    def test_reload_neither_accepts_leaking_audio_nor_late_effect_after_cancel(self):
        with self.assertRaisesRegex(ValueError, "tone stuck"):
            verify_loaded_trace((self.active, {**self.natural, "pcm": 40}), cancelled=False)
        with self.assertRaisesRegex(ValueError, "still executed"):
            verify_loaded_trace((self.active, {**self.cancelled, "complete": True}), cancelled=True)

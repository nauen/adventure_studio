from unittest import TestCase

from adventure_studio.scumm_costume_sound import CostumeSoundBinding, costume_sound_marker, costume_sound_slot, costume_sound_table


class ClassicCostumeSoundSlotsTest(TestCase):
    def test_only_the_eight_classic_cue_commands_are_recognized(self):
        for slot in range(1, 9):
            self.assertEqual(costume_sound_slot(costume_sound_marker(slot)), slot)
        for token in ("SOUND(0)", "SOUND(9)", "SOUND(2);use", "SOUND(03)", "COUNT", "FrameA", None):
            self.assertIsNone(costume_sound_slot(token))

    def test_table_is_sparse_stable_and_does_not_replace_later_slots(self):
        one = CostumeSoundBinding(1, "Footstep")
        three = CostumeSoundBinding(3, "Relay")
        self.assertEqual(costume_sound_table((three, one)), "setActorSounds([Footstep,0,Relay]);")
        self.assertEqual(costume_sound_table(()), "")
        with self.assertRaisesRegex(ValueError, "einmal"):
            costume_sound_table((one, one))

    def test_invalid_project_identifiers_and_slots_are_not_compiler_input(self):
        for slot, name in ((True, "Tone"), (0, "Tone"), (9, "Tone"), (1, "Invalid);")):
            with self.subTest(slot=slot, name=name), self.assertRaises(ValueError):
                CostumeSoundBinding(slot, name)

    def test_only_streams_that_cannot_finish_an_engine_frame_are_rejected(self):
        from adventure_studio.scumm_costume_sound import validate_costume_sound_track
        validate_costume_sound_track(("Frame", "SOUND(8)"), True)
        validate_costume_sound_track(("SOUND(1)", "Frame"), False)
        validate_costume_sound_track(("SOUND(8)",), False)
        validate_costume_sound_track(("Frame", "COUNT"), False)  # Existing unmodified tracks.
        for commands, loop in ((("SOUND(1)", "COUNT"), True), (("Frame", "SOUND(8)"), False),
                               (("SOUND(1)", "Frame", "COUNT"), False)):
            with self.subTest(commands=commands, loop=loop), self.assertRaises(ValueError):
                validate_costume_sound_track(commands, loop)

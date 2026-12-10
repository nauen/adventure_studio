from unittest import TestCase

from adventure_studio.scumm_music_master_level import (
    ReadMasterMusicLevelStep, SetMasterMusicLevelStep, master_music_commands,
)


class MasterMusicLevelContract(TestCase):
    def test_native_boundaries_and_flushed_stock_getter(self):
        resolve = lambda name: "ASGameVar_" + name
        self.assertEqual(master_music_commands(SetMasterMusicLevelStep(0), resolve),
                         ("imSetMasterVolume(0);", "soundKludge([-1]);"))
        self.assertEqual(master_music_commands(ReadMasterMusicLevelStep("Saved"), resolve),
                         ("imGetMasterVolume();", "soundKludge([-1]);", "ASGameVar_Saved = VAR_SOUNDRESULT;"))
        with self.assertRaises(ValueError):
            SetMasterMusicLevelStep(128)

    def test_dynamic_restoration_uses_existing_value_and_no_clamp(self):
        code = "\n".join(master_music_commands(SetMasterMusicLevelStep("Saved"),
                                               lambda value: "ASGameVar_" + value))
        self.assertIn("ASGameVar_Saved >= 0 && ASGameVar_Saved <= 127", code)
        self.assertIn("imSetMasterVolume(ASGameVar_Saved);", code)

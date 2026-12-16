import unittest

from adventure_studio.scumm_music_playback import MusicPlaybackStep, music_playback_command


class MusicPlaybackContract(unittest.TestCase):
    def test_tempo_rate_matches_classic_imuse_and_does_not_restart_the_piece(self):
        resolve = lambda name: "ResRoom::" + name
        for percent, rate in ((0, 0), (50, 64), (100, 128), (150, 192), (200, 255)):
            with self.subTest(percent=percent):
                step = MusicPlaybackStep("Theme", "tempo", percent)
                self.assertEqual(music_playback_command(step, resolve),
                                 f"imPlayerSetSpeed(ResRoom::Theme,{rate});")

    def test_absolute_pitch_can_raise_lower_and_restore_the_original(self):
        for semitones in (-12, -5, 0, 5, 12):
            with self.subTest(semitones=semitones):
                step = MusicPlaybackStep("Theme", "pitch", semitones)
                self.assertEqual(music_playback_command(step, lambda _: "Theme"),
                                 f"imPlayerSetTranspose(Theme,0,{semitones});")

    def test_pan_moves_a_running_piece_without_resetting_individual_channel_pan(self):
        for position in (-64, -32, 0, 32, 63):
            with self.subTest(position=position):
                step = MusicPlaybackStep("Theme", "pan", position)
                self.assertEqual(music_playback_command(step, lambda _: "Theme"),
                                 f"imPlayerSetPan(Theme,{position});")

    def test_priority_uses_the_full_native_range_for_a_running_named_piece(self):
        for rank in (0, 16, 128, 200, 255):
            with self.subTest(rank=rank):
                step = MusicPlaybackStep("Theme", "priority", rank)
                self.assertEqual(music_playback_command(step, lambda _: "Theme"),
                                 f"imPlayerSetPriority(Theme,{rank});")

    def test_normal_actions_survive_combined_studio_save_and_resolve_track(self):
        from adventure_studio.scumm_bootstrap import named_music_bootstrap_assets
        from adventure_studio.scumm_music_playback import MUSIC_PLAYBACK_ACTIONS
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from station_music_bus_stop_scenario import PANEL, PLAYER_A, ROOM, seed

        story, raw = seed()
        key = (ROOM, PANEL, "Close")
        for operation, value in (("tempo", 150), ("pitch", -5), ("pan", -64), ("priority", 200)):
            raw = append_sequence_step(raw, *key, MUSIC_PLAYBACK_ACTIONS[operation],
                                       None, None, PLAYER_A, value)
        saved = canonical_studio_project(story, raw)
        story, reopened = parse_studio_project(saved)
        self.assertEqual(canonical_studio_project(story, reopened), saved)
        doc = parse_document(reopened)
        item = next(seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == key)
        self.assertEqual(item.steps, (MusicPlaybackStep(PLAYER_A, "tempo", 150),
                                      MusicPlaybackStep(PLAYER_A, "pitch", -5),
                                      MusicPlaybackStep(PLAYER_A, "pan", -64),
                                      MusicPlaybackStep(PLAYER_A, "priority", 200)))
        self.assertEqual(named_music_bootstrap_assets((item,), doc.rooms), {f"ASMusic_{PLAYER_A}": PLAYER_A})
        self.assertEqual(sequence_step_fields(reopened, "|".join(key), 0)[:5],
                         (MUSIC_PLAYBACK_ACTIONS["tempo"], None, None, PLAYER_A, 150))
        with self.assertRaisesRegex(ValueError, "MIDI-Musikstück"):
            append_sequence_step(reopened, *key, MUSIC_PLAYBACK_ACTIONS["tempo"], None, None, "Missing", 100)

    def test_invalid_values_rejected(self):
        for operation, value in (("tempo", 201), ("tempo", True), ("pitch", -13), ("pitch", 13), ("pan", -65), ("pan", 64), ("pan", 0.1), ("priority", -1), ("priority", 256), ("missing", 0)):
            with self.subTest(operation=operation, value=value), self.assertRaises(ValueError):
                MusicPlaybackStep("Theme", operation, value)


if __name__ == "__main__":
    unittest.main()

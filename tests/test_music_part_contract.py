import unittest

from adventure_studio.scumm_bootstrap import named_music_bootstrap_assets
from adventure_studio.scumm_music_parts import MUSIC_PART_ACTIONS, MusicPartStep, music_part_command, part_choices, part_target
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from station_music_bus_stop_scenario import PANEL, PLAYER_A, ROOM, seed


class MusicPartContract(unittest.TestCase):
    def test_action_add_edit_reopen_preserve_channel_and_named_resource(self):
        story, raw = seed()
        self.assertIn((f"{PLAYER_A} · MIDI-Kanal 1", "0:" + PLAYER_A),
                      part_choices(parse_document(raw).music_assets))
        key = (ROOM, PANEL, "Close")
        for operation, percent in (("level", 40), ("off", None), ("on", None)):
            raw = append_sequence_step(raw, *key, MUSIC_PART_ACTIONS[operation], None, None,
                                       part_target(PLAYER_A, 0), percent)
        saved = canonical_studio_project(story, raw)
        story, reopened = parse_studio_project(saved)
        self.assertEqual(canonical_studio_project(story, reopened), saved)
        doc = parse_document(reopened)
        sequence = next(s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == key)
        self.assertEqual(sequence.steps, (MusicPartStep(PLAYER_A, 0, "level", 40),
                                          MusicPartStep(PLAYER_A, 0, "off"), MusicPartStep(PLAYER_A, 0, "on")))
        self.assertEqual(named_music_bootstrap_assets((sequence,), doc.rooms), {f"ASMusic_{PLAYER_A}": PLAYER_A})
        self.assertEqual(sequence_step_fields(reopened, "|".join(key), 0)[:5],
                         (MUSIC_PART_ACTIONS["level"], None, None, "0:" + PLAYER_A, 40))
        with self.assertRaisesRegex(ValueError, "MIDI-Kanal"):
            append_sequence_step(reopened, *key, MUSIC_PART_ACTIONS["off"], None, None, part_target(PLAYER_A, 8), None)

    def test_native_uses_same_player_and_preserves_level_when_toggling(self):
        ref = lambda _: "ResRoom::Theme"
        self.assertEqual(music_part_command(MusicPartStep("Theme", 2, "level", 40), ref),
                         "imPlayerSetPartVolume(ResRoom::Theme,2,51);")
        self.assertEqual(music_part_command(MusicPartStep("Theme", 2, "off"), ref),
                         "imPlayerSetOnOff(ResRoom::Theme,2,0);")
        self.assertEqual(music_part_command(MusicPartStep("Theme", 2, "on"), ref),
                         "imPlayerSetOnOff(ResRoom::Theme,2,1);")
        with self.assertRaises(ValueError):
            MusicPartStep("Theme", 16, "on")


if __name__ == "__main__":
    unittest.main()

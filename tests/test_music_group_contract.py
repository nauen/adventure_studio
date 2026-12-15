import unittest

from adventure_studio.scumm_music_groups import (
    AssignMusicGroupStep, MusicGroup, SetMusicGroupCapacityStep, SetMusicGroupLevelStep,
    add_music_group, music_group_command,
)


class MusicGroupContract(unittest.TestCase):
    def test_group_names_are_author_facing_and_native_slots_stay_stable(self):
        groups = (MusicGroup("Grundthema", 6), MusicGroup("Alarmmusik", 0))
        self.assertEqual(add_music_group(groups, "  Verstärkung  "),
                         (*groups, MusicGroup("Verstärkung", 1)))
        with self.assertRaisesRegex(ValueError, "bereits"):
            add_music_group(groups, "ALARMmusik")
        with self.assertRaisesRegex(ValueError, "sichtbaren Namen"):
            add_music_group(groups, "Alarm\nGruppe")
        with self.assertRaisesRegex(ValueError, "acht"):
            add_music_group(tuple(MusicGroup(f"Gruppe {i}", i) for i in range(8)), "Weiter")

    def test_volume_assignment_and_capacity_export_separate_native_operations(self):
        groups = (MusicGroup("Erkundung", 0), MusicGroup("Alarm", 3))

        def command(step):
            def midi(track):
                self.assertEqual(track, "Warnmelodie")
                return "ResRoom::ASMusic_Warnmelodie"
            return music_group_command(step, groups, midi)

        self.assertEqual(command(AssignMusicGroupStep(3, "Warnmelodie")),
                         "imSetVolchan(ResRoom::ASMusic_Warnmelodie,3);")
        for percent, native in ((0, 0), (50, 64), (100, 127)):
            self.assertEqual(command(SetMusicGroupLevelStep(3, percent)),
                             f"imSetChannelVolume(3,{native});")
        self.assertEqual(command(SetMusicGroupCapacityStep(3, 1)), "imSetVolchanEntry(3,1);")
        self.assertEqual(command(SetMusicGroupCapacityStep(3)), "imSetVolchanEntry(3,8);")
        with self.assertRaisesRegex(ValueError, "vorhandene Musikgruppe"):
            command(SetMusicGroupLevelStep(6, 100))
        with self.assertRaises(ValueError):
            SetMusicGroupLevelStep(0, -1)
        with self.assertRaises(ValueError):
            SetMusicGroupCapacityStep(0, 9)

    def test_project_round_trip_keeps_labels_slots_and_actions(self):
        from dataclasses import replace
        from adventure_studio.scumm_project import InteractionSequence, canonical_json, parse_document
        from adventure_studio.studio_sequences import compose_story_project
        from station_music_bus_stop_scenario import PANEL, PLAYER_A, ROOM, seed

        story, raw = seed()
        document = parse_document(raw)
        groups = (MusicGroup("Grundthema", 2),)
        steps = (AssignMusicGroupStep(2, PLAYER_A), SetMusicGroupCapacityStep(2, 1),
                 SetMusicGroupLevelStep(2, 37))
        inter = InteractionSequence(ROOM, PANEL, "Close", steps)
        edited = replace(document, music_groups=groups,
                         interaction_sequences=(*document.interaction_sequences, inter))
        encoded = canonical_json(edited)
        for data in (encoded, compose_story_project(story, encoded)):
            reopened = parse_document(data)
            self.assertEqual(reopened.music_groups, groups)
            self.assertEqual(next(seq for seq in reopened.interaction_sequences
                                  if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PANEL, "Close")).steps, steps)
        with self.assertRaisesRegex(ValueError, "vorhandene Musikgruppe"):
            parse_document(canonical_json(replace(edited, music_groups=())))
        with self.assertRaisesRegex(ValueError, "eindeutigen Namen"):
            parse_document(canonical_json(replace(edited, music_groups=(*groups, MusicGroup("grundthema", 4)))))
        bad = replace(inter, steps=(AssignMusicGroupStep(2, "nicht_vorhanden"),))
        with self.assertRaisesRegex(ValueError, "MIDI-Musikstück"):
            parse_document(canonical_json(replace(
                edited, interaction_sequences=(*document.interaction_sequences, bad))))


if __name__ == "__main__":
    unittest.main()

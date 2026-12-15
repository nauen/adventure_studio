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


if __name__ == "__main__":
    unittest.main()

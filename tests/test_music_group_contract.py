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
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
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
        saved = canonical_studio_project(story, encoded)
        reopened_story, reopened_native = parse_studio_project(saved)
        self.assertEqual(reopened_story, story)
        self.assertEqual(canonical_studio_project(reopened_story, reopened_native), saved)
        for data in (encoded, compose_story_project(story, encoded), reopened_native):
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

    def test_native_export_preserves_active_track_assignment_and_escape_order(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences, named_music_bootstrap_assets
        from adventure_studio.scumm_project import DelayStep, InteractionSequence, MusicCueStep, parse_document
        from station_music_bus_stop_scenario import PANEL, PLAYER_A, ROOM, seed

        _, raw = seed()
        document = parse_document(raw)
        assignment = AssignMusicGroupStep(2, PLAYER_A)
        owner = f"ASMusic_{PLAYER_A}"
        direct_reference = InteractionSequence(ROOM, PANEL, "Close", (assignment,))
        self.assertEqual(named_music_bootstrap_assets((direct_reference,), document.rooms), {owner: PLAYER_A})
        inter = InteractionSequence(ROOM, PANEL, "Close",
                                    (DelayStep(2), MusicCueStep("start", PLAYER_A), assignment,
                                     SetMusicGroupCapacityStep(2, 1), SetMusicGroupLevelStep(2, 37)),
                                    skippable=True)
        room = next(room for room in document.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(
            scummc_room_source(room), ROOM, (inter,), document.actors, document.costumes,
            room, inventory_rooms=document.rooms, music_assets=document.music_assets,
            music_groups=(MusicGroup("Grundthema", 2),))
        case = emitted.split("case Close:", 1)[1].split("case LookAt:", 1)[0]
        regular, skip = case.split("} override {", 1)
        for part in (regular, skip):
            calls = [f"imStartSound(ResRoom::{owner});", f"imSetVolchan(ResRoom::{owner},2);",
                     "imSetVolchanEntry(2,1);", "imSetChannelVolume(2,47);"]
            offsets = [part.index(call) for call in calls]
            self.assertEqual(offsets, sorted(offsets))
        self.assertIn("ASCommittedSteps = 0;", case)
        self.assertIn("if (ASCommittedSteps < 2)", skip)
        self.assertNotIn("delaySeconds", skip)

    def test_regular_sequence_actions_keep_named_group_selection_on_edit(self):
        from adventure_studio.scumm_music_groups import ASSIGN_MUSIC_GROUP, SET_MUSIC_GROUP_LEVEL, group_target
        from adventure_studio.studio_sequences import append_sequence_step, create_music_group, sequence_step_fields
        from station_music_bus_stop_scenario import PANEL, PLAYER_A, ROOM, seed

        _, raw = seed()
        raw = create_music_group(raw, "Grundthema")
        key = (ROOM, PANEL, "Close")
        raw = append_sequence_step(raw, *key, ASSIGN_MUSIC_GROUP, PLAYER_A, None, group_target(0), None)
        raw = append_sequence_step(raw, *key, SET_MUSIC_GROUP_LEVEL, None, None, group_target(0), 0)
        self.assertEqual(sequence_step_fields(raw, "|".join(key), 0)[:5],
                         (ASSIGN_MUSIC_GROUP, PLAYER_A, None, group_target(0), None))
        self.assertEqual(sequence_step_fields(raw, "|".join(key), 1)[:5],
                         (SET_MUSIC_GROUP_LEVEL, None, None, group_target(0), 0))


if __name__ == "__main__":
    unittest.main()

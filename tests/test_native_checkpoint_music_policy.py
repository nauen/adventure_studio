"""Prepared native source contract; one explicit setting belongs to a whole slot."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, set_checkpoint_music_mode


def source(raw):
    doc = parse_document(raw)
    room = doc.rooms[0]
    return inject_interaction_sequences(scummc_room_source(room), room.name,
                                        doc.interaction_sequences, doc.actors, doc.costumes,
                                        room, inventory_rooms=doc.rooms,
                                        checkpoint_music_modes=doc.checkpoint_music_modes)


class NativeCheckpointMusicPolicy(TestCase):
    def setUp(self):
        raw = canonical_json(GameDocument("CheckpointMusic", (scrolling_fixture(), destination_fixture())))
        for verb, kind, slot in (("Push", "Zwischenstand sichern", 17), ("Pull", "Zwischenstand laden", 17),
                                  ("Open", "Zwischenstand sichern", 18), ("Close", "Zwischenstand laden", 18)):
            raw = append_sequence_step(raw, "Harbor", "Door", verb, kind, None, None, None, slot)
        self.raw = raw

    def test_existing_unconfigured_slots_keep_the_exact_legacy_commands(self):
        emitted = source(self.raw)
        self.assertIn("saveLoadThing(1,17);", emitted)
        self.assertIn("saveLoadThing(2,17);", emitted)
        self.assertNotIn("saveSound(", emitted)

    def test_one_slot_mode_is_persisted_and_emitted_at_both_sides_of_the_same_slot(self):
        raw = set_checkpoint_music_mode(self.raw, 17, "restore")
        raw = set_checkpoint_music_mode(raw, 18, "keep")
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        emitted = source(raw)
        for opcode in (1, 2):
            self.assertRegex(emitted, rf"saveLoadThing\({opcode},17\);\s+saveSound\(1\);")
            self.assertRegex(emitted, rf"saveLoadThing\({opcode},18\);\s+saveSound\(0\);")
        self.assertEqual(emitted.count("saveSound("), 4)

    def test_combined_studio_document_keeps_checkpoint_policy_without_affecting_other_slots(self):
        from station_checkpoint_music_policy_scenario import input_project
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        story, raw, _ = input_project()
        raw = set_checkpoint_music_mode(raw, 18, "keep")
        raw = set_checkpoint_music_mode(raw, 17, "restore")
        loaded_story, loaded = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, loaded_story)
        self.assertEqual(loaded, raw)
        self.assertEqual(parse_document(loaded).checkpoint_music_modes, ((17, "restore"), (18, "keep")))
        self.assertEqual(parse_document(set_checkpoint_music_mode(loaded, 17, "default")).checkpoint_music_modes,
                         ((18, "keep"),))
        with self.assertRaises(ValueError):
            set_checkpoint_music_mode(loaded, 18, "arbitrary")

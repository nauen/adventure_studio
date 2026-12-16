"""Small first-use contract for a game-controlled save slot, independent of the menu."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (append_sequence_step, sequence_step_fields,
                                               set_sequence_scene_input, set_sequence_skippable)

SAVE = "Zwischenstand sichern"
LOAD = "Zwischenstand laden"


class NativeScriptedCheckpoint(TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("Checkpoint", (scrolling_fixture(), destination_fixture())))

    def append(self, raw, verb, label, slot):
        return append_sequence_step(raw, "Harbor", "Door", verb, label, None, None, None, slot)

    def test_existing_interaction_round_trips_two_distinct_commands(self):
        raw = self.append(self.raw, "Push", SAVE, 1)
        raw = self.append(raw, "Pull", LOAD, 1)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Push", 0)[4], 1)
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Pull", 0)[4], 1)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms)
        self.assertEqual(source.count("saveLoadThing(1,1);"), 1)
        self.assertEqual(source.count("saveLoadThing(2,1);"), 1)

    def test_byte_slot_range_is_not_a_two_digit_limit(self):
        for slot in (0, 100, 255):
            with self.subTest(slot=slot):
                self.append(self.raw, "Push", SAVE, slot)
        for slot in (-1, 256, 1.5):
            with self.subTest(slot=slot), self.assertRaisesRegex(ValueError, "Zwischenstand"):
                self.append(self.raw, "Pull", LOAD, slot)

    def test_checkpoint_runs_once_after_the_skip_scope_and_controls_close(self):
        raw = self.append(self.raw, "Push", "Warten", 1)
        raw = self.append(raw, "Push", SAVE, 1)
        with self.assertRaisesRegex(ValueError, "letzte"):
            self.append(raw, "Push", "Warten", 1)
        key = "Harbor|Door|Push"
        raw = set_sequence_scene_input(raw, key, True, True, ("Checkpoint", key, False, False, False),
                                       pause_background=True)
        doc = parse_document(set_sequence_skippable(raw, key, True))
        room = doc.rooms[0]
        verb = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms).split("case Push:", 1)[1]
        request = "saveLoadThing(1,1);"
        self.assertEqual(verb.count(request), 1)
        for restored in ("                }\n            }\n", "softCursorOn();", "softUserPutOn();", "freezeUnfreeze(0);"):
            self.assertLess(verb.index(restored), verb.index(request))

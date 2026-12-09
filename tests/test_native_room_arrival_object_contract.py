"""Enter the target room through an authored native object's approach point."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_step_fields, set_sequence_scene_input, set_sequence_skippable,
)

ENTER = "Raum an einem Objekt betreten"
WALK = "Raum an einem Objekt betreten und weiterlaufen"
DOOR = ("Harbor", "Door", "Pull")
KEY = "|".join(DOOR)
STAIRS = "Cellar::Stairs"


class NativeArrivalAtObjectContract(TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("Arrival", (scrolling_fixture(), destination_fixture())))

    def source(self, raw):
        document = parse_document(raw)
        room = document.rooms[0]
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms)

    def test_enter_uses_qualified_destination_once_after_controls_restore(self):
        raw = append_sequence_step(self.raw, *DOOR, "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, *DOOR, ENTER, None, None, STAIRS, None)
        raw = set_sequence_scene_input(raw, KEY, True, True, ("Arrival", KEY, False, False, False),
                                       pause_background=True)
        raw = set_sequence_skippable(raw, KEY, True)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, KEY, 1)[:4], (ENTER, None, None, STAIRS))
        code = self.source(raw)
        self.assertIn("object Cellar::Stairs;", code)
        verb = code.split("case Pull:", 1)[1]
        transition = "startRoomWithEgo(Cellar::Stairs, Cellar, -1, -1);"
        self.assertEqual(verb.count(transition), 1)
        self.assertLess(verb.index("} override {"), verb.index("softUserPutOn();"))
        self.assertLess(verb.index("softUserPutOn();"), verb.index(transition))
        self.assertLess(verb.index("softCursorOn();"), verb.index(transition))

    def test_optional_second_point_is_not_used_for_plain_arrival(self):
        raw = append_sequence_step(self.raw, *DOOR, WALK, None, None, STAIRS, None, x=208, y=123)
        self.assertEqual(sequence_step_fields(raw, KEY, 0)[:7], (WALK, None, None, STAIRS, None, 208, 123))
        self.assertIn("startRoomWithEgo(Cellar::Stairs, Cellar, 208, 123);", self.source(raw))

    def test_bad_destination_does_not_fall_back_to_default_entrance(self):
        for target in ("Cellar::Door", "Other::Stairs", "Cellar"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "Eintrittsobjekt|Zielraum"):
                append_sequence_step(self.raw, *DOOR, ENTER, None, None, target, None)

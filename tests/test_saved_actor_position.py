"""Use two saved game values as native actor room coordinates."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from test_native_object_script_running import source_fixture


KIND = "Figur an gespeicherte Position setzen"
KEY = "Service|StatusPanel|Pull"


def author(raw, actor="SpeakerRobot", x="var:SavedX", y="var:SavedY"):
    return append_sequence_step(raw, "Service", "StatusPanel", "Pull", KIND, actor, y, x, None)


class SavedActorPositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw = source_fixture()

    def test_roundtrip_keeps_coordinates_in_order_and_checks_room_bounds(self):
        raw = author(self.raw)
        raw = set_sequence_skippable(raw, KEY, True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(raw, reopened)
        self.assertEqual(sequence_step_fields(reopened, KEY, 0)[:4],
                         (KIND, "SpeakerRobot", "var:SavedY", "var:SavedX"))
        doc = parse_document(reopened)
        self.assertLessEqual({"SavedX","SavedY"}, set(game_variable_names(doc)))
        room = next(x for x in doc.rooms if x.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          doc.interaction_sequences, doc.actors, doc.costumes, room)
        fragment="putActorAt(SpeakerRobot, ASGameVar_SavedX, ASGameVar_SavedY, VAR_ROOM);"
        self.assertEqual(src.count(fragment), 2)
        for part in src.split("} override {",1):
            self.assertIn("getActorRoom(SpeakerRobot) == VAR_ROOM", part)
            self.assertIn(f"ASGameVar_SavedX >= 0 && ASGameVar_SavedX < {room.geometry.room_width}", part)
            self.assertIn(f"ASGameVar_SavedY >= 0 && ASGameVar_SavedY < {room.geometry.room_height}", part)
        self.assertIn("if (ASCommittedSteps < 1)", src)

    def test_dynamic_list_reference_validated_before_the_read(self):
        from dataclasses import replace
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.scumm_state_lists import StateList

        doc = replace(parse_document(self.raw), state_lists=(StateList("Targets", "Ziele", (220,288)),))
        doc = parse_document(author(canonical_json(doc), x="var:cellvar:Targets:Slot"))
        room = next(x for x in doc.rooms if x.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          doc.interaction_sequences, doc.actors, doc.costumes, room,
                                          state_lists=doc.state_lists)
        index = src.index("ASGameVar_Slot >= 1 && ASGameVar_Slot <= 2")
        read = src.index("ASStateList_Targets[ASGameVar_Slot - 1]")
        self.assertLess(index, read)
        self.assertIn(") {\n                if (ASStateList_Targets[", src[index:])

    def test_walk_to_saved_point_keeps_native_path_and_escape_order(self):
        label = "Figur zu gespeicherter Position laufen lassen"
        raw = append_sequence_step(self.raw, "Service", "StatusPanel", "Pull", label,
                                   "SpeakerRobot", "var:SavedY", "var:SavedX", None)
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Auf Actor warten",
                                   "SpeakerRobot", None, None, None)
        raw = set_sequence_skippable(raw, KEY, True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(sequence_step_fields(reopened, KEY, 0)[:4],
                         (label, "SpeakerRobot", "var:SavedY", "var:SavedX"))
        doc = parse_document(reopened)
        room = next(x for x in doc.rooms if x.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          doc.interaction_sequences, doc.actors, doc.costumes, room)
        normal, override = src.split("} override {", 1)
        walk = "walkActorTo(SpeakerRobot, ASGameVar_SavedX, ASGameVar_SavedY);"
        for section in (normal, override):
            self.assertLess(section.index("ASGameVar_SavedX >= 0"), section.index(walk))
            self.assertLess(section.index(walk), section.index("waitForActor(SpeakerRobot);"))
            self.assertNotIn("putActorAt(SpeakerRobot, ASGameVar_SavedX", section)
        self.assertIn("ASCommittedSteps < 1", override)
        self.assertIn("ASCommittedSteps < 2", override)

    def test_cannot_read_arbitrary_expression_or_place_unknown_actor(self):
        for kw in ({"actor":"NotAnActor"}, {"x":"var:Outside()+1"}, {"y":"13"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                author(self.raw, **kw)

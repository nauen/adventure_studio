"""Store live figure and object coordinates as ordinary existing game values."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from test_native_object_script_running import source_fixture


KIND = "Raumposition als Spielwert speichern"
KEY = "Service|StatusPanel|Open"


def apply(raw, source, target):
    return append_sequence_step(raw, "Service", "StatusPanel", "Open", KIND,
                                source, None, "var:" + target, None)


class RoomPositionSampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw = source_fixture()

    def test_roundtrip_records_axis_and_guards_source_presence(self):
        raw = apply(self.raw, "actor:x:SpeakerRobot", "RobotX")
        raw = apply(raw, "object:y:Door2", "DoorY")
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(raw, reopened)
        self.assertEqual(sequence_step_fields(reopened, KEY, 1)[:4],
                         (KIND, "object:y:Door2", None, "var:DoorY"))
        doc = parse_document(reopened)
        self.assertLessEqual({"RobotX", "DoorY"}, set(game_variable_names(doc)))
        room = next(x for x in doc.rooms if x.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertIn("getActorRoom(SpeakerRobot) == VAR_ROOM", src)
        self.assertIn("ASGameVar_RobotX = getObjectX(SpeakerRobot);", src)
        self.assertIn("getObjectOwner(Door2) == 15", src)
        self.assertIn("ASGameVar_DoorY = getObjectY(Door2);", src)
        self.assertLess(src.index("object Door2;"), src.index("object StatusPanel {"))

    def test_guard_rejects_bad_axis_foreign_object_or_missing_actor(self):
        for source in ("actor:z:Robot", "object:x:CoolingPanel", "actor:x:ImaginaryRobot"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "Position"):
                apply(self.raw, source, "Result")

    def test_escape_commits_unreached_sample_after_prior_move_in_authored_order(self):
        raw = append_sequence_step(self.raw, "Service", "StatusPanel", "Open", "Actor versetzen",
                                   "SpeakerRobot", None, None, None, 90, 130)
        raw = apply(raw, "actor:y:SpeakerRobot", "RobotY")
        raw = set_sequence_skippable(raw, KEY, True)
        doc = parse_document(raw)
        room = next(x for x in doc.rooms if x.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name,
                                          doc.interaction_sequences, doc.actors, doc.costumes, room)
        override = src.split("} override {",1)[1]
        self.assertLess(override.index("putActorAt(SpeakerRobot,"), override.index("ASGameVar_RobotY = getObjectY(SpeakerRobot);"))
        self.assertIn("if (ASCommittedSteps < 2)", override)

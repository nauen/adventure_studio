import tempfile
from pathlib import Path
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import sequence_choices, set_sequence_condition
from station_actor_presence_composed_contract import ROBOT, author
from test_station_native_sound_condition import author_trial


class NativeActorPresenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = author(author_trial(raw))

    def test_select_known_actor_in_another_room_and_compile_live_guard(self):
        document = parse_document(self.raw)
        robot = next(actor for actor in document.actors if actor.id == "SpeakerRobot")
        self.assertEqual(robot.room, "Service")
        for room_name, operator in (("Service", "=="), ("Airlock", "!=")):
            room = next(item for item in document.rooms if item.name == room_name)
            code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                document.interaction_sequences, document.actors,
                                                document.costumes, room, (*document.sound_assets,
                                                                         *document.device_sound_assets))
            self.assertIn(f"if(!(getActorRoom(SpeakerRobot) {operator} VAR_ROOM)) return;", code)
            if room_name == "Airlock":
                self.assertIn("isSoundRunning(EvacuationSignal)", code)
        self.assertIn(("Airlock / EvacuationPanel / Pull [wenn Actor SpeakerRobot nicht im Raum]",
                       f"Airlock|EvacuationPanel|Pull|{ROBOT}|0"), sequence_choices(self.raw))

    def test_reject_unknown_actor_and_injected_source(self):
        identity = f"Service|StatusPanel|Pull|{ROBOT}|1"
        for actor in ("MissingFigure", "SpeakerRobot);stopMusic()"):
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                set_sequence_condition(self.raw, identity, f"native:actor-in-current-room:{actor}", 1)

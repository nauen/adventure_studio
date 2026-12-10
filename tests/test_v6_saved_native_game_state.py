"""Actual object and inventory values must be writable as ordinary game values."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


KIND = "Spielzustand als Spielwert speichern"


class SavedNativeGameStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def append(self, raw, source, target):
        return append_sequence_step(raw, "Service", "StatusPanel", "Close", KIND, source,
                                    None, f"var:{target}", None)

    def test_roundtrip_compiles_real_runtime_values_into_normal_game(self):
        raw = self.append(self.raw, "object-state:Relay", "RelayState")
        raw = self.append(raw, "inventory-count:SpeakerRobot", "RobotItems")
        doc = parse_document(raw)
        self.assertIn("RelayState", game_variable_names(doc))
        self.assertIn("RobotItems", game_variable_names(doc))
        room = next(r for r in doc.rooms if r.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                         doc.interaction_sequences, doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn("ASGameVar_RelayState = getObjectState(Relay);", source)
        self.assertIn("ASGameVar_RobotItems = getInventoryCount(SpeakerRobot);", source)
        self.assertNotIn("AS-DIAG", source)

    def test_objects_are_addressed_by_room_and_declared_before_use(self):
        raw = self.append(self.raw, "object-state:Relay", "Here")
        raw = self.append(raw, "object-state:Control::Tool", "Elsewhere")
        doc = parse_document(raw)
        room = next(r for r in doc.rooms if r.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                         doc.interaction_sequences, doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertLess(source.index("    object Relay;"), source.index("    object StatusPanel {"))
        self.assertLess(source.index("room Control;"), source.index("object Control::Tool;"))
        self.assertLess(source.index("object Control::Tool;"), source.index("room Service {"))
        self.assertIn("ASGameVar_Elsewhere = getObjectState(Control::Tool);", source)

    def test_rejects_unknown_foreign_or_untyped_values(self):
        for source in ("object-state:Coolant", "object-state:Missing::Tool",
                       "object-state:Reactor::Tool", "inventory-count:Control::Tool", "inventory-count:UnknownActor",
                       "invented:Relay", "object-state:Relay);breakHere()"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.append(self.raw, source, "Result")

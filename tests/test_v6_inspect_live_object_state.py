"""Named test points can measure actual room state, not only author variables."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_native_inspection import NativeInspectionPoint, bind_inspection_point, inspection_value_choices
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


class LiveObjectInspectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.identity = "Service|StatusPanel|Close"
        cls.document = parse_document(append_sequence_step(
            raw, "Service", "StatusPanel", "Close", "Objektzustand setzen", None, None, "Relay", 0))

    def test_selected_interaction_offers_ordinary_names_and_measures_actual_object(self):
        choices = dict(inspection_value_choices(self.document, self.identity))
        ref = choices["Objektzustand: Ersatzrelais"]
        self.assertNotIn("Objektzustand: Kuehlmittel", choices)
        point = NativeInspectionPoint(self.identity, ref, "roomstate001")
        bind_inspection_point(self.document, self.document.interaction_sequences, point)
        self.assertIn("ASInspectionValue = getObjectState(Relay);", point.marker_commands("before", ""))
        self.assertIn("dbgPrint", point.after_commands("Messpunkt", [(0, 0, 0), (255, 255, 255)], ""))

    def test_actual_inventory_size_uses_selected_figure_without_mirroring_a_game_value(self):
        point = NativeInspectionPoint(self.identity, "inventory-count:SpeakerRobot", "roomstate001")
        bind_inspection_point(self.document, self.document.interaction_sequences, point)
        self.assertIn("ASInspectionValue = getInventoryCount(SpeakerRobot);", point.marker_commands("after", ""))

    def test_invalid_or_stale_watch_selection_cannot_turn_into_native_source(self):
        with self.assertRaises(ValueError):
            NativeInspectionPoint(self.identity, "object-state:Relay);breakHere()", "roomstate001")
        invalid = NativeInspectionPoint(self.identity, "object-state:Coolant", "roomstate001")
        with self.assertRaises(ValueError):
            bind_inspection_point(self.document, self.document.interaction_sequences, invalid)

"""Author and export contract for measuring two changing game values in Station 7."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_list, sequence_step_fields
from examples.build_station import EXAMPLE, author_project


LABEL = "Abweichung zweier Spielwerte berechnen"


class RelayOffsetContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def source(self, raw):
        _, restored = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(restored)
        room = next(room for room in doc.rooms if room.name == "Service")
        return inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, state_lists=doc.state_lists,
        )

    def test_existing_two_sources_and_target_remain_current_after_reload(self):
        raw = append_sequence_step(self.raw, "Service", "StatusPanel", "Pull", LABEL,
                                   "var:ReactorSignal", "var:RelaySignal", "var:RelayOffset", None)
        self.assertEqual(sequence_step_fields(raw, "Service|StatusPanel|Pull", 0)[:4],
                         (LABEL, "var:ReactorSignal", "var:RelaySignal", "var:RelayOffset"))
        generated = self.source(raw)
        self.assertIn("ASGameVar_RelayOffset = abs(ASGameVar_ReactorSignal - ASGameVar_RelaySignal);", generated)

    def test_dynamic_source_index_is_checked_before_read_and_destination_write(self):
        raw, list_id = save_state_list(self.raw, None, "Relaiswerte", (45, 48, 52))
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", LABEL,
                                   f"var:cellvar:{list_id}:LeftSlot", f"var:cellvar:{list_id}:RightSlot",
                                   f"var:cellvar:{list_id}:ResultSlot", None)
        code = self.source(raw)
        self.assertRegex(code, r"if \([^\n]*ASGameVar_LeftSlot >= 1 && ASGameVar_LeftSlot <= 3"
                             r"[^\n]*\{[^\n]*ASGameVar_ResultSlot - 1\][^\n]*abs")
        self.assertIn("ASGameVar_ResultSlot >= 1 && ASGameVar_ResultSlot <= 3", code)

        self.assertIn("ASGameVar_RightSlot >= 1 && ASGameVar_RightSlot <= 3", code)

    def test_incomplete_or_nonexistent_operand_is_rejected(self):
        for second in (None, "RelaySignal", "var:cell:missing:0"):
            with self.subTest(second=second), self.assertRaises(ValueError):
                append_sequence_step(self.raw, "Service", "StatusPanel", "Pull", LABEL,
                                     "var:ReactorSignal", second, "var:RelayOffset", None)

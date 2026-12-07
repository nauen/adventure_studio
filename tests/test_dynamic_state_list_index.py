"""Dynamic list selection is one-based, conditional, and safe on invalid indexes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, save_state_list, set_sequence_condition,
)


class DynamicStateListIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw, key = save_state_list(raw, None, "Archivfächer", [101, 2, 7, 9, -103])
        cls.reference = f"var:cellvar:{key}:Archivfach"

    def test_selected_list_slot_roundtrips_and_native_bounds_are_control_flow(self):
        raw = append_sequence_step(self.raw, "Office", "Photo", "Pull", "Spielvariable setzen",
                                   None, None, "var:Archivfach", 2)
        raw = append_sequence_step(raw, "Office", "Photo", "Pull", "Spielvariable setzen",
                                   None, None, self.reference, 11)
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 100, 54, subtitle="FACH GEPRUEFT")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", self.reference, 0, "!=")
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        document = parse_document(native)
        office = next(room for room in document.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(office), office.name, document.interaction_sequences,
                                              document.actors, document.costumes, office, document.sound_assets,
                                              inventory_rooms=document.rooms)
        index = "ASGameVar_Archivfach"
        dynamic = f"ASStateList_List1[{index} - 1]"
        self.assertIn(f"{dynamic} = 11;", source)
        self.assertIn(f"{dynamic} != 0", source)
        self.assertRegex(source, rf"if\s*\([^\n]*{index}[^\n]*1[^\n]*{index}[^\n]*5[^\n]*\)\s*\{{")
        # Eager && is not a guard for the native array access.
        self.assertRegex(source, r"\?[^\n]*ASStateList_List1\[[^\n]*:\s*0")

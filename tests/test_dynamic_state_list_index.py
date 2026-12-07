"""Dynamic list selection is one-based, conditional, and safe on invalid indexes."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, remove_state_list, save_state_list,
    sequence_choices, sequence_steps, set_sequence_condition,
    set_sequence_skippable,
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
                                              inventory_rooms=document.rooms, state_lists=document.state_lists)
        index = "ASGameVar_Archivfach"
        dynamic = f"ASStateList_List1[{index} - 1]"
        self.assertIn(f"{dynamic} = 11;", source)
        self.assertIn(f"{dynamic} != 0", source)
        self.assertRegex(source, rf"if\s*\([^\n]*{index}[^\n]*1[^\n]*{index}[^\n]*5[^\n]*\)\s*\{{")
        # Eager && is not a guard for the native array access.
        self.assertRegex(source, r"\?[^\n]*ASStateList_List1\[[^\n]*:\s*0")

    def test_is_an_ordered_mutation_and_an_invalid_index_is_not_a_value_for_or(self):
        raw = append_sequence_step(self.raw, "Office", "Photo", "Pull", "Spielvariable ändern",
                                   None, None, self.reference, 1)
        raw = set_sequence_skippable(raw, "Office|Photo|Pull", True)
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 100, 54, subtitle="FACH GEPRUEFT")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", "var:Archivfach", 0,
                                     second_target=self.reference, second_value=0,
                                     second_operator="!=", join="or")
        doc = parse_document(raw)
        self.assertIn("Archivfach", game_variable_names(doc))
        self.assertIn("Archivfächer · Platz aus Archivfach: Änderung +1", sequence_steps(raw, "Office|Photo|Pull"))
        self.assertFalse(any("cellvar:" in name for name in game_variable_names(doc)))
        with self.assertRaisesRegex(ValueError, "Werteliste"):
            remove_state_list(raw, "List1")
        room = next(room for room in doc.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, room, doc.sound_assets,
                                              state_lists=doc.state_lists)
        index = "ASGameVar_Archivfach"
        read = "ASStateList_List1[ASGameVar_Archivfach - 1]"
        self.assertIn(f"({index} == 0) || ((({index} >= 1 && {index} <= 5) ? ({read} != 0) : 0))", source)
        self.assertEqual(source.count(f"{read} = {read} + (1);"), 2)
        self.assertIn("if (ASCommittedSteps < 1)", source)
        self.assertNotIn("int ASBefore_cellvar", source)

    def test_selected_slot_and_explicit_invalid_selector_can_be_alternative_hints(self):
        raw = append_sequence_step(self.raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 100, 54, subtitle="FACH GEPRUEFT")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", self.reference, 0, "!=")
        identity, = [value for _, value in sequence_choices(raw) if value.startswith("Office|Photo|LookAt|")]
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            duplicate_sequence_variant(raw, identity, "var:Archivfach", 2)
        revised = duplicate_sequence_variant(raw, identity, "var:Archivfach", 0)
        self.assertEqual(len([s for s in parse_document(revised).interaction_sequences
                              if (s.room, s.hotspot_id, s.verb) == ("Office", "Photo", "LookAt")]), 2)

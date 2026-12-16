"""A changing code can share one interaction for all matching input values."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, save_state_list, sequence_choices, set_sequence_condition,
)


class LiveGameValueComparisonTest(unittest.TestCase):
    def test_compare_two_variable_values_after_project_roundtrip(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 54, subtitle="CODE STIMMT")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", "var:Eingabe", "var:Archivcode")
        identity, = [value for _, value in sequence_choices(raw) if value.startswith("Office|Photo|LookAt|")]
        raw = duplicate_sequence_variant(raw, identity, "var:Eingabe", "var:Archivcode", "!=")
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        project = parse_document(reopened)
        room = next(item for item in project.rooms if item.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, project.interaction_sequences,
                                              project.actors, project.costumes, room, project.sound_assets,
                                              inventory_rooms=project.rooms, state_lists=project.state_lists)
        self.assertIn("ASGameVar_Eingabe == ASGameVar_Archivcode", source)
        self.assertIn("ASGameVar_Eingabe != ASGameVar_Archivcode", source)


    def test_complementary_reversed_pairs_and_invalid_dynamic_rhs(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, short = save_state_list(raw, None, "Kurz", [11, 23])
        raw, long = save_state_list(raw, None, "Lang", [11, 23, 45])
        lhs, rhs = f"var:cellvar:{short}:Fach", f"var:cellvar:{long}:Fach"
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 120, 54, subtitle="CODE")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", "var:Fach", 0, ">",
                                     second_target=lhs, second_value=rhs, second_operator="<",
                                     additional_conditions=(("and", "var:Fach", "<=", "var:MaxFach"),))
        identity, = [value for _, value in sequence_choices(raw) if value.startswith("Office|Photo|LookAt|")]
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            duplicate_sequence_variant(raw, identity, "var:Fach", 0, ">",
                                       second_target=rhs, second_value=lhs, second_operator=">")
        revised = duplicate_sequence_variant(raw, identity, "var:Fach", 0, ">",
                                             second_target=rhs, second_value=lhs, second_operator="<=")
        project = parse_document(revised)
        room = next(item for item in project.rooms if item.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, project.interaction_sequences,
                                              project.actors, project.costumes, room, project.sound_assets,
                                              inventory_rooms=project.rooms, state_lists=project.state_lists)
        self.assertIn("ASGameVar_Fach <= ASGameVar_MaxFach", source)
        self.assertIn(
            "((ASGameVar_Fach >= 1 && ASGameVar_Fach <= 2 && ASGameVar_Fach >= 1 && ASGameVar_Fach <= 3)"
            f" ? (ASStateList_{short}[ASGameVar_Fach - 1] < ASStateList_{long}[ASGameVar_Fach - 1]) : 0)",
            source)

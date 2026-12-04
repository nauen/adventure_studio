"""Normal interaction branches compare the number of items actually held."""
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_condition_form,
    set_sequence_condition, sequence_choices,
)

ACTION = "Workshop|Back2|Pull"
TARGET = "native:inventory-count:Ego"


class InventoryCountConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(raw, "Workshop", "Back2", "Pull",
                                       "Gesprochene Zeile", None, None, None, None,
                                       subtitle="Vier Gegenstaende dabei.")

    def variants(self, boundary=3):
        raw = set_sequence_condition(self.raw, ACTION, TARGET, 4, operator=">=")
        _, key = next(choice for choice in sequence_choices(raw)
                      if choice[1].startswith(ACTION + "|"))
        self.assertEqual(sequence_condition_form(parse_document(raw), key)[:3],
                         (TARGET, 4, ">="))
        return duplicate_sequence_variant(raw, key, TARGET, boundary, operator="<=")

    def test_native_count_limits_author_both_branches_without_a_mirror_variable(self):
        raw = self.variants()
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        room = next(r for r in doc.rooms if r.name == "Workshop")
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertIn("getInventoryCount(VAR_EGO) >= 4", code)
        self.assertIn("getInventoryCount(VAR_EGO) <= 3", code)

    def test_rejects_branches_that_overlap_at_the_boundary(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.variants(boundary=4)

    def test_numeric_count_stays_typed_in_the_editor_and_saved_project(self):
        for invalid in (-1, 0.5, True, 32768):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                set_sequence_condition(self.raw, ACTION, TARGET, invalid)
        with self.assertRaises(ValueError):
            set_sequence_condition(self.raw, ACTION, TARGET, 2, operator="bad comparer")
        with self.assertRaises(ValueError):
            set_sequence_condition(self.raw, ACTION, "native:inventory-count:NotAnActor", 1)

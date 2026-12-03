"""L10.2b: one native Use source can have disjoint state alternatives."""
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    duplicate_sequence_variant,
    sequence_choices,
    set_sequence_condition,
)
from test_source_bound_use import source_bound_project


class UseGuardAlternativeTests(unittest.TestCase):
    def setUp(self):
        self.story, raw = source_bound_project()
        self.raw = set_sequence_condition(
            raw, "Workshop|Console|Use|item:TokenA", "var:Enabled", 1,
            second_target="var:Mode", second_value=1, second_operator=">=",
        )
        self.first = next(
            identity for _, identity in sequence_choices(self.raw)
            if identity.startswith("Workshop|Console|Use|item:TokenA|")
        )

    def test_disjoint_combined_guards_roundtrip_for_same_source(self):
        raw = duplicate_sequence_variant(
            self.raw, self.first, "var:Enabled", 1,
            second_target="var:Mode", second_value=-1, second_operator="<=",
        )
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual((story, native), (self.story, raw))
        alternatives = tuple(
            (item.condition_variable, item.condition_state, item.condition_second_target,
             item.condition_second_operator, item.condition_second_value)
            for item in parse_document(native).interaction_sequences
            if (item.room, item.hotspot_id, item.verb, item.use_item_id)
            == ("Workshop", "Console", "Use", "TokenA")
        )
        self.assertCountEqual(alternatives, [
            ("Enabled", 1, "var:Mode", ">=", 1),
            ("Enabled", 1, "var:Mode", "<=", -1),
        ])

    def test_overlapping_combined_guards_rejected(self):
        # The two alternatives would both match Enabled=1, Mode=1.
        with self.assertRaises(ValueError):
            duplicate_sequence_variant(
                self.raw, self.first, "var:Enabled", 1,
                second_target="var:Mode", second_value=1, second_operator="<=",
            )

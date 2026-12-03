"""L10.2b: one native Use source can have disjoint state alternatives."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_selected_sequence_step,
    author_use_consumption,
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
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            duplicate_sequence_variant(
                self.raw, self.first, "var:Enabled", 1,
                second_target="var:Mode", second_value=1, second_operator="<=",
            )

    def test_native_selects_before_consuming_and_keeps_other_operand_independent(self):
        raw = duplicate_sequence_variant(
            self.raw, self.first, "var:Enabled", 1,
            second_target="var:Mode", second_value=-1, second_operator="<=",
        )
        other = next(
            identity for _, identity in sequence_choices(raw)
            if identity.startswith("Workshop|Console|Use|item:TokenA|")
            and identity != self.first
        )
        raw = append_selected_sequence_step(raw, other, "Warten", None, None, None, 3)
        raw = author_use_consumption(raw, "Workshop", "Console", True, item_id="TokenA")
        document = parse_document(raw)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            export_document(document, directory)
            source = inject_interaction_sequences(
                (directory / "Workshop.scc").read_text(),
                "Workshop", document.interaction_sequences, document.actors,
                document.costumes, document.rooms[0],
            )
        console = source.split("    object Console {", 1)[1].split("\n    object ", 1)[0]
        first, second = console.split("if(objB == TokenB", 1)
        self.assertIn("ASGameVar_Mode >= 1", first)
        self.assertIn("ASGameVar_Mode <= -1", first)
        self.assertEqual(first.count("setObjectOwner(TokenA, 0);"), 1)
        self.assertLess(first.index("if(ASUseVariant == 0) return;"),
                        first.index("setObjectOwner(TokenA, 0);"))
        variant_one, variant_two = first.split("if(ASUseVariant == 2)", 1)
        self.assertNotIn("delaySeconds(3);", variant_one)
        self.assertIn("delaySeconds(3);", variant_two)
        self.assertIn("delaySeconds(2);", second)
        self.assertNotIn("ASGameVar_Mode", second)

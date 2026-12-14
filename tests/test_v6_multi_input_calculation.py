"""Contract for the visual definition of an ordinary multi-input formula."""
from unittest import TestCase

from adventure_studio.scumm_named_calculation import CalculateWithNamedFormula
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_named_calculation_controls import formula_fields
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    NAMED_CALCULATION_KIND, append_sequence_step, save_named_calculation,
)
from check_v6_linked_named_calculation import PANEL, ROOM, seed

LABEL = "Kalibrierung pro Einheit"
INPUTS = ("Gesamtwert", "Anzahl")
FORMULA = ("+", ("/", "Gesamtwert", "Anzahl"), 1)
FALLBACK = 17
CALLS = (("Open", "CalibrationA", (80, 2)), ("Close", "CalibrationB", (8, 0)))


def authored_fixture():
    """Model fixture for the existing native witness: 41 and the zero case 17."""
    story, raw = seed()
    raw, formula_id = save_named_calculation(raw, None, LABEL, INPUTS, FORMULA, FALLBACK)
    for verb, target, operands in CALLS:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, NAMED_CALCULATION_KIND,
                                   formula_id, None, "var:" + target, None, subtitle=operands)
    return story, raw


class MultiInputCalculationTest(TestCase):
    def test_existing_format_preserves_more_than_one_named_input_and_division_fallback(self):
        story, raw = authored_fixture()
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        document = parse_document(reopened)
        formula, = document.named_calculations
        self.assertEqual((formula.label, formula.inputs, formula.expression, formula.zero_divisor_result),
                         (LABEL, INPUTS, FORMULA, FALLBACK))
        for verb, target, operands in CALLS:
            sequence, = (item for item in document.interaction_sequences
                         if (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, verb))
            self.assertEqual(sequence.steps, (CalculateWithNamedFormula(formula.id, target, operands),))
        code = formula.scummc()
        self.assertIn("if (ASCalculationInput1 == 0) { VAR_RETURN = 17; return; }", code)
        self.assertIn("VAR_RETURN = ((ASCalculationInput0 / ASCalculationInput1) + 1);", code)

    def test_normal_definition_editor_does_not_make_an_ordinary_two_input_formula_read_only(self):
        _, raw = authored_fixture()
        formula, = parse_document(raw).named_calculations
        self.assertIsNotNone(formula_fields(formula))

from unittest import TestCase

from adventure_studio.studio_formula_draft import (
    formula_part, formula_parts, formula_preview, replace_formula_part,
)


class FormulaDraftTest(TestCase):
    def test_grouping_and_named_operands_are_readable_without_source_syntax(self):
        expression = ("+", ("/", "Gesamtwert", "Anzahl"), 1)
        self.assertEqual(formula_preview(expression), "((„Gesamtwert“ ÷ „Anzahl“) + 1)")
        self.assertEqual([path for _, path in formula_parts(expression)], ["", "L", "LL", "LR", "R"])
        self.assertEqual(formula_part(expression, "LR"), "Anzahl")
        self.assertEqual(formula_part(expression), expression)

    def test_substitute_selected_subexpression_without_rewriting_siblings(self):
        original = ("-", ("+", "A", 2), 3)
        self.assertEqual(replace_formula_part(original, "LR", ("*", "B", 2)),
                         ("-", ("+", "A", ("*", "B", 2)), 3))
        self.assertEqual(replace_formula_part(original, "", "A"), "A")
        self.assertEqual(original, ("-", ("+", "A", 2), 3))

    def test_never_update_another_operand_if_selected_part_was_removed(self):
        for path in ("RZ", "LL", "?"):
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "nicht mehr vorhanden"):
                    formula_part(("*", 1, 2), path)
                with self.assertRaisesRegex(ValueError, "nicht mehr vorhanden"):
                    replace_formula_part(("*", 1, 2), path, "B")

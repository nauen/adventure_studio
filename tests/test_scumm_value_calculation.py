import unittest

from adventure_studio.scumm_value_calculation import CalculateGameValueStep


class GameValueCalculationTests(unittest.TestCase):
    def setUp(self):
        self.expression = {"Result": "R", "Source": "S", "Cell": "A[I - 1]"}.__getitem__
        self.bounds = {"Cell": "I >= 1 && I <= 5"}.get

    def test_four_calculations_preserve_operand_order(self):
        for op in ("+", "-", "*", "/"):
            with self.subTest(op=op):
                step = CalculateGameValueStep("Result", -7, op, "var:Source")
                expected = f"R = -7 {op} S;"
                if op == "/":
                    expected = f"if (S != 0) {{ {expected} }}"
                self.assertEqual(step.scummc(self.expression, self.bounds), expected)

    def test_bounds_checked_before_reading_dynamic_divisor_or_target(self):
        step = CalculateGameValueStep("Cell", "var:Source", "/", "var:Cell")
        self.assertEqual(
            step.scummc(self.expression, self.bounds),
            "if (I >= 1 && I <= 5) { if (A[I - 1] != 0) { A[I - 1] = S / A[I - 1]; } }",
        )

    def test_known_zero_and_unsupported_or_nonnumeric_values_are_rejected(self):
        for left, op, right in ((2, "/", 0), (1, "%", 2), (True, "+", 1), (1, "+", 32768),
                                ("Source", "-", 1), ("var:", "+", 1)):
            with self.subTest(left=left, op=op, right=right):
                with self.assertRaises(ValueError):
                    CalculateGameValueStep("Result", left, op, right)

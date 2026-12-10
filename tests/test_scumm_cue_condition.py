from unittest import TestCase

from adventure_studio.scumm_cue_condition import ContinueCueIf


class CueConditionContract(TestCase):
    def test_native_current_value_is_not_captured_at_start(self):
        def symbol(name):
            return "ASGameVar_" + name

        self.assertEqual(ContinueCueIf("Pressure", ">=", 2).scummc(symbol),
                         "unless (ASGameVar_Pressure >= 2) return;")
        self.assertEqual(ContinueCueIf("Pressure", "!=", "Target").scummc(symbol),
                         "unless (ASGameVar_Pressure != ASGameVar_Target) return;")

    def test_rejects_noncode_data(self):
        for inputs in (("Pressure", "and", 2), ("Pressure", "==", True),
                       ("Pressure", "<", 32768), ("Pressure", "==", "X);"), ("", "<", 2)):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                ContinueCueIf(*inputs)

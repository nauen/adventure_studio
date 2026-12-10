"""Call-site values are validated and keep the declaration's native operand order."""
import unittest
from adventure_studio.scumm_cue_condition import cue_call_values


class CueCallOperandResolutionTest(unittest.TestCase):
    def test_explicit_and_default_sources_follow_cue_inputs_not_binding_order(self):
        names = ("First", "Second", "Third", "Fourth")
        values = (("Third", "var:OtherValue"), ("First", 7), ("Fourth", -32768))
        self.assertEqual(cue_call_values(names, values), (7, "var:Second", "var:OtherValue", -32768))
        self.assertEqual(cue_call_values(names, ()), tuple(f"var:{key}" for key in names))
        self.assertEqual(cue_call_values((), ()), ())

    def test_invalid_key_type_or_value_cannot_disappear_or_reach_native_code(self):
        bad = ((("First", 1), ("First", 2)), (("Unknown", 7),), (("First", True),),
               (("First", 32768),), (("First", "var:Injected();"),), (("First", "UntypedName"),))
        for bindings in bad:
            with self.subTest(bindings=bindings), self.assertRaisesRegex(ValueError, "Startwert|Eingabe"):
                cue_call_values(("First",), bindings)

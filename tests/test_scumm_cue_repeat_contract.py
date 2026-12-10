from unittest import TestCase

from adventure_studio.scumm_cue_repeat import checked_repetitions, emit_cue_repeat, positive_operand


class CueRepeatTests(TestCase):
    def test_existing_default_remains_byte_equal(self):
        body = "        breakXTimes(15);\n"
        self.assertEqual(emit_cue_repeat(1, body, "        "), body)
        self.assertEqual(emit_cue_repeat(4, "", "        "), "")

    def test_reuses_steps_and_yields_only_between_iterations(self):
        body = "        ASGameVar_Proof += 1;\n"
        source = emit_cue_repeat(3, body, "        ")
        self.assertEqual(source.count("ASGameVar_Proof += 1;"), 1)
        self.assertIn("int ASCueIteration;", source)
        self.assertIn("ASCueIteration < 3", source)
        self.assertIn("if (ASCueIteration + 1 < 3) breakScript();", source)

    def test_emitted_components_fit_actual_native_push_width(self):
        import re
        for number in (1, 32767, 32768, 65535, 65536, 2 ** 31 - 1):
            expression = positive_operand(number)
            self.assertTrue(all(int(n) <= 32767 for n in re.findall(r"\d+", expression)))
            self.assertTrue(re.fullmatch(r"[\d ()*+]+", expression))
            self.assertEqual(eval(expression, {"__builtins__": {}}), number)
        for invalid in (False, None, 1.0, "4", 0, -1, 2 ** 31):
            with self.assertRaises(ValueError):
                checked_repetitions(invalid)

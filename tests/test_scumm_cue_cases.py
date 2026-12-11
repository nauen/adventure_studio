from unittest import TestCase

from adventure_studio.scumm_cue_cases import CueCase, CueCases


def steps_text(steps, indent):
    return "".join(f"{indent}{step};\n" for step in steps)


class CueCasesTests(TestCase):
    def test_selects_once_and_leaves_each_case_before_common_actions(self):
        names = []

        def symbol(name):
            names.append(name)
            return "ASGameVar_" + name

        cases = CueCases("Signal", (CueCase(1, ("delaySeconds(2)", "Signal = 2")),
                                   CueCase(2, ())), ("Fallback()",))
        native = cases.scummc(symbol, steps_text, "  ") + "  Continue();\n"
        self.assertEqual(names, ["Signal"])
        self.assertEqual(native, """  switch (ASGameVar_Signal) {
      case 1:
          delaySeconds(2);
          Signal = 2;
          break;
      case 2:
          break;
      default:
          Fallback();
  }
  Continue();
""")

    def test_rejects_duplicate_values_instead_of_silently_hiding_a_case(self):
        with self.assertRaisesRegex(ValueError, "nur einmal"):
            CueCases("Signal", (CueCase(7, ()), CueCase(7, ("Ignored()",))))
        for value in (True, 32768, -32769, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                CueCase(value, ())

    def test_default_only_and_noop_need_no_native_selection(self):
        def unused(_):
            self.fail("Variable should not be read without cases")

        self.assertEqual(CueCases("Signal", (), ("Fallback()",)).scummc(unused, steps_text, " "),
                         " Fallback();\n")
        self.assertEqual(CueCases("Signal", ()).scummc(unused, steps_text, " "), "")

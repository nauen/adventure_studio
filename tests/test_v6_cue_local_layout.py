"""Temporary values are isolated from captured inputs and native loop slots."""
import unittest

from adventure_studio.scumm_cue_local_layout import CueLocalLayout


class CueLocalLayoutTests(unittest.TestCase):
    def test_labels_do_not_become_source_or_alias_a_same_named_input(self):
        layout = CueLocalLayout(("Probe",), ("Probe", "Probe; umschalten"), True)
        self.assertEqual(layout.argument_symbols(), {"Probe": "ASCueInput0"})
        self.assertEqual(layout.temporary_symbols(), {"Probe": "ASCueLocal0", "Probe; umschalten": "ASCueLocal1"})
        self.assertEqual(layout.declarations("  "), "  int ASCueLocal0;\n  int ASCueLocal1;\n")
        self.assertEqual(layout.repeat_address(), 0x4003)

    def test_uses_the_compiler_budget_instead_of_an_artificial_variable_limit(self):
        names = tuple(f"Wert {i}" for i in range(16))
        self.assertEqual(len(CueLocalLayout((), names, False).temporary_symbols()), 16)
        self.assertEqual(CueLocalLayout(names[:5], names[5:15], True).repeat_address(), 0x400F)
        with self.assertRaisesRegex(ValueError, "17.*16"):
            CueLocalLayout(names[:5], names[5:], True)

    def test_existing_signature_and_empty_declarations_are_unchanged(self):
        layout = CueLocalLayout(("Left", "Right"), (), False)
        self.assertEqual(layout.argument_symbols(), {"Left": "ASCueInput0", "Right": "ASCueInput1"})
        self.assertEqual(layout.declarations("  "), "")
        self.assertIsNone(layout.repeat_address())
        with self.assertRaisesRegex(ValueError, "unterschiedliche Namen"):
            CueLocalLayout((), ("Probe", "Probe"), False)

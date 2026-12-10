from unittest import TestCase

from adventure_studio.scumm_live_caption import ApplyCaptionValueStep, ClearCaptionValueStep, SetCaptionValueStep, caption_variable_symbol


class LiveCaptionSourceTest(TestCase):
    def test_caption_storage_and_verb_update_are_separate_native_operations(self):
        set_value = SetCaptionValueStep("Instruction", 'Probe "ein": 50%')
        self.assertEqual(set_value.scummc(), 'ASCaption_Instruction = "Probe \\"ein\\": 50%%";')
        self.assertEqual(ApplyCaptionValueStep("ASCustomVerb0", "Instruction").scummc(),
                         ("setCurrentVerb(ASCustomVerb0);", "setVerbNameString(ASCaption_Instruction);", "redrawVerb();"))
        self.assertEqual(ClearCaptionValueStep("Instruction").scummc(), "undim(ASCaption_Instruction);")

    def test_normal_text_and_source_operands_are_kept_separate(self):
        self.assertEqual(SetCaptionValueStep("Empty", "").scummc(), 'ASCaption_Empty = "";')
        with self.assertRaises(ValueError):
            SetCaptionValueStep("Malformed);", "A").scummc()
        with self.assertRaises(ValueError):
            ApplyCaptionValueStep("Open);", "Okay").scummc()
        with self.assertRaisesRegex(ValueError, "269"):
            SetCaptionValueStep("Long", "x" * 270).scummc()

    def test_long_text_value_names_follow_the_native_symbol_length(self):
        name = "2_" + "Z" * 243
        self.assertEqual(len(caption_variable_symbol(name)), 255)
        self.assertIn(caption_variable_symbol(name), SetCaptionValueStep(name, "Ready").scummc())
        with self.assertRaisesRegex(ValueError, "245"):
            SetCaptionValueStep(name + "Z", "Ready")

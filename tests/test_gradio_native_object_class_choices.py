"""Named clickability and numerical object classes share the real condition form."""
import importlib.util
import unittest

from adventure_studio.studio_sequences import sequence_choices
from test_native_object_class_condition import IDENTITY, TARGET
import test_native_object_class_condition as class_contract


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ObjectClassConditionFormTest(unittest.TestCase):
    def test_named_state_hides_numbers_and_generic_classes_keep_the_value(self):
        from adventure_studio.studio_gradio import make_app

        class_contract.NativeObjectClassConditionTest.setUpClass()
        raw = class_contract.NativeObjectClassConditionTest.raw
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn for entry in make_app().fns.values()}
        form = callbacks["native_condition_update"](raw, IDENTITY, "LanternRoom", None, None)
        self.assertIn(("Lichtschalter (LightSwitch): ist unanklickbar", f"{TARGET}:untouchable"),
                      form[0]["choices"])
        self.assertEqual(form[1]["value"], 0)
        edited = callbacks["native_condition_save_form"](
            raw, IDENTITY, f"{TARGET}:untouchable", None, form[-2], "LanternRoom",
            5, ">", None, 0, "==", "and")
        saved = next(iter(edited.values()))
        key = next(k for _, k in sequence_choices(saved) if k.startswith(IDENTITY + "|"))
        opened = callbacks["native_condition_update"](saved, key, "LanternRoom", None, None)
        self.assertEqual(opened[0]["value"], f"{TARGET}:untouchable")
        self.assertFalse(opened[1]["visible"])
        self.assertFalse(opened[2]["visible"])
        generic = callbacks["refresh_condition_resource"](saved, f"{TARGET}:has", key, "LanternRoom")
        self.assertTrue(generic[1]["visible"])
        self.assertEqual(generic[1]["label"], "Objektklasse (1–32)")
        self.assertFalse(generic[2]["visible"])

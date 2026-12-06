"""Both position comparators retain the right action when changing variants."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_steps
from test_native_actor_position_condition import ACTOR, CASES


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class PositionVariantCallbackTest(unittest.TestCase):
    def test_select_and_replace_only_the_chosen_x_or_y_variant(self):
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn for entry in make_app().fns.values()}
        for panel, axis, threshold, _ in CASES:
            identity = "|".join(panel)
            target = f"native:actor-position-{axis}:{ACTOR}"
            raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None,
                                       None, 12, subtitle="#fa3060")
            cond = callbacks["native_condition_update"](raw, identity, "Service", None, None)[-2]
            lower = callbacks["native_condition_save_form"](
                raw, identity, target, None, cond, "Service", threshold, "<", None, 0, "==", "and")
            low_id = f"{identity}|{target}|{threshold}|<"
            saved = next(iter(lower.values()))
            cond = callbacks["native_condition_update"](saved, low_id, "Service", None, None)[-2]
            upper = callbacks["native_duplicate_variant"](
                saved, low_id, target, None, cond, "Service", threshold, ">=", None, 0, "==", "and")
            high_id = f"{identity}|{target}|{threshold}|>="
            both = next(iter(upper.values()))
            for current in (low_id, high_id):
                view = callbacks["native_choose_sequence"](both, current)
                self.assertEqual(view[-2][:2], (current, 0))
            changed = callbacks["native_replace_step"](
                None, both, high_id, 0, view[-2], "Raumfarbe setzen", None,
                None, None, 12, None, None, "S", "#30faf0", None, "", None, None)
            raw = next(iter(changed.values()))
            self.assertIn("#fa3060", sequence_steps(raw, low_id)[0])
            self.assertIn("#30faf0", sequence_steps(raw, high_id)[0])

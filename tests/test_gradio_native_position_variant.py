"""Both position comparators retain the right action when changing variants."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_steps
from test_native_actor_position_condition import ACTOR, CASES


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class PositionVariantCallbackTest(unittest.TestCase):
    def test_select_and_replace_only_the_chosen_x_or_y_variant(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in make_app().fns.values()}
        update = callbacks["native_condition_update"]
        loaded_state, rows_state = (widget for widget in update.outputs if isinstance(widget, gr.State))

        def condition_inputs(project, identity, room):
            fields = dict(zip(update.outputs, update.fn(project, identity, room, None, None), strict=True))
            return fields[loaded_state], fields[rows_state]

        select = callbacks["native_choose_sequence"]
        replace = callbacks["native_replace_step"]
        for panel, axis, threshold, _ in CASES:
            room = panel[0]
            identity = "|".join(panel)
            target = f"native:actor-position-{axis}:{ACTOR}"
            raw = append_sequence_step(raw, *panel, "Raumfarbe setzen", None, None,
                                       None, 12, subtitle="#fa3060")
            loaded, draft = condition_inputs(raw, identity, room)
            lower = callbacks["native_condition_save_form"].fn(
                raw, identity, target, None, None, None, loaded, room, draft,
                threshold, "<", None, 0, "==", "and", None, None, "", "")
            low_id = f"{identity}|{target}|{threshold}|<"
            self.assertEqual(lower[loaded_state][0], low_id)
            saved = next(iter(lower.values()))
            upper = callbacks["native_duplicate_variant"].fn(
                saved, low_id, target, None, None, None, lower[loaded_state], room, lower[rows_state],
                threshold, ">=", None, 0, "==", "and", None, None, "", "")
            high_id = f"{identity}|{target}|{threshold}|>="
            self.assertEqual(upper[loaded_state][0], high_id)
            both = next(iter(upper.values()))
            for current in (low_id, high_id):
                view = dict(zip(select.outputs, select.fn(both, current, room), strict=True))
                loaded = view[replace.inputs[4]]
                self.assertEqual(loaded[:2], (current, 0))
            fields = {"native-action-kind": "Raumfarbe setzen", "native-action-amount": 12,
                      "native-action-face-direction": "S", "native-action-subtitle": "#30faf0"}
            changed = replace.fn(None, both, high_id, 0, loaded,
                                 *(fields.get(widget.elem_id) for widget in replace.inputs[5:]))
            raw = next(iter(changed.values()))
            self.assertIn("#fa3060", sequence_steps(raw, low_id)[0])
            self.assertIn("#30faf0", sequence_steps(raw, high_id)[0])

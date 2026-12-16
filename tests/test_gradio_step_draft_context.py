"""When selecting a step, a duplicate reactive load must not erase a draft."""

import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_steps, set_sequence_condition,
)
from station_assigned_walkbox_fixture_contract import prepare


def output(callback, result, *, elem_id=None, component=None):
    value = next(value for control, value in zip(callback.outputs, result, strict=True)
                 if control is component or (elem_id is not None and
                     getattr(control, "elem_id", None) == elem_id))
    # Gradio sends an update for action-specific precision along with the value.
    # Preserve gr.skip() (an update with no value) for duplicate draft loads.
    if isinstance(value, dict) and value.get("__type__") == "update" and "value" in value:
        return value["value"]
    return value


def action_amount(callback, result):
    return output(callback, result, elem_id="native-action-amount")


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class StepDraftContextTest(unittest.TestCase):
    def test_variant_and_step_refresh_share_the_loaded_action_context(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        before = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                      "Objektzustand setzen", None, None, "StatusPanel", 0)
        base = "Service|StatusPanel|Open"
        target = "native:actor-on-walkbox:SpeakerRobot:2"
        yes, no = f"{base}|{target}|1", f"{base}|{target}|0"
        raw = duplicate_sequence_variant(set_sequence_condition(before, base, target, 1),
                                         yes, target, 0)
        app = make_app()
        callbacks = {getattr(entry.fn, "__name__", ""): entry for entry in app.fns.values()}
        updater = callbacks["native_step_update"]
        shown = updater.fn(raw, no, 0, None)
        self.assertEqual(action_amount(updater, shown), 0)
        self.assertIn("StatusPanel", output(updater, shown, elem_id="native-action-step-selection"))
        state = updater.inputs[-1]
        loaded = output(updater, shown, component=state)
        self.assertEqual(updater.fn(raw, no, 0, loaded), (gr.skip(),) * len(shown))
        self.assertNotEqual(output(updater, updater.fn(raw, yes, 0, loaded), component=state), loaded)
        selector = callbacks["native_choose_sequence"]
        self.assertEqual(action_amount(selector, selector.fn(raw, no, "Service", loaded)), gr.skip())
        self.assertEqual(action_amount(selector, selector.fn(raw, yes, "Service", loaded)), 0)
        replace_step = callbacks["native_replace_step"]
        authored = {"native-action-amount": 1}
        draft = dict(zip(updater.outputs, shown, strict=True))
        args = []
        for field in replace_step.inputs[5:]:
            elem_id = getattr(field, "elem_id", None)
            if elem_id in authored:
                args.append(authored[elem_id])
            else:
                value = draft.get(field, getattr(field, "value", None))
                if isinstance(value, dict) and value.get("__type__") == "update":
                    value = value.get("value", getattr(field, "value", None))
                args.append(value)
        with self.assertRaises(gr.Error):
            replace_step.fn(None, raw, yes, 0, loaded, *args)
        edited = replace_step.fn(None, raw, no, 0, loaded, *args)[replace_step.inputs[1]]
        self.assertEqual(sequence_steps(edited, no), ("Objekt StatusPanel: Zustand 1",))
        self.assertEqual(sequence_steps(edited, yes), ("Objekt StatusPanel: Zustand 0",))
        self.assertEqual(action_amount(updater, updater.fn(edited, no, 0, loaded)), 1)

    def test_only_direct_selection_can_reload_the_shared_step_form(self):
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        sequence = next(c for c in app.blocks.values()
                        if getattr(c, "elem_id", None) == "native-condition-sequence")
        amount = next(c for c in app.blocks.values()
                      if getattr(c, "elem_id", None) == "native-action-amount")
        by_name = {getattr(f.fn, "__name__", ""): f for f in app.fns.values()}
        direct = by_name["native_choose_sequence"]
        self.assertIn((sequence._id, "input"), direct.targets)
        self.assertFalse(direct.queue, "Selecting an interaction must not wait on unrelated refresh jobs")
        self.assertIn(amount, direct.outputs)
        condition_selection = next(c for c in app.blocks.values()
                                   if getattr(c, "elem_id", None) == "native-condition-selection")
        self.assertIn(condition_selection, direct.outputs)
        self.assertNotIn((sequence._id, "change"), by_name["native_condition_update"].targets)
        for name in ("native_choose_sequence", "native_step_update"):
            self.assertTrue(all(event == "input" for _, event in by_name[name].targets))

    def test_choose_sequence_sets_amount_and_summary_together(self):
        from adventure_studio.studio_gradio import make_app
        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                   "Objektzustand setzen", None, None, "StatusPanel", 0)
        raw = append_sequence_step(raw, "Service", "AlarmPanel", "Close",
                                   "Objektzustand setzen", None, None, "StatusPanel", 1)
        app = make_app()
        select = next(f for f in app.fns.values()
                      if getattr(f.fn, "__name__", "") == "native_choose_sequence")
        chosen = select.fn(raw, "Service|StatusPanel|Open")
        self.assertEqual(chosen[1], "1. Objekt StatusPanel: Zustand 0")
        self.assertEqual(action_amount(select, chosen), 0)
        by_field = {getattr(control, "elem_id", None): value
                    for control, value in zip(select.outputs, chosen, strict=True)}
        self.assertEqual(by_field["native-condition-selection"], "Service / StatusPanel / Open")
        self.assertEqual(action_amount(select, select.fn(raw, "Service|AlarmPanel|Close")), 1)

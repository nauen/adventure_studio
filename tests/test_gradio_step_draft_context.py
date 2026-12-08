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


def action_amount(callback, result):
    return next(value for control, value in zip(callback.outputs, result, strict=True)
                if getattr(control, "elem_id", None) == "native-action-amount")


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
        self.assertIn("StatusPanel", shown[-1])
        self.assertEqual(updater.fn(raw, no, 0, shown[-2]), (gr.skip(),) * len(shown))
        self.assertNotEqual(updater.fn(raw, yes, 0, shown[-2])[-2], shown[-2])
        replace_step = callbacks["native_replace_step"].fn
        args = ("Objektzustand setzen", None, None, "StatusPanel", 1, 320, 100, "S", "", None, "", None, None)
        with self.assertRaises(gr.Error):
            replace_step(None, raw, yes, 0, shown[-2], *args)
        edited = next(iter(replace_step(None, raw, no, 0, shown[-2], *args).values()))
        self.assertEqual(sequence_steps(edited, no), ("Objekt StatusPanel: Zustand 1",))
        self.assertEqual(sequence_steps(edited, yes), ("Objekt StatusPanel: Zustand 0",))
        self.assertEqual(action_amount(updater, updater.fn(edited, no, 0, shown[-2])), 1)

    def test_switched_interaction_shares_authoring_order_with_variant_edits(self):
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        sequence = next(c for c in app.blocks.values()
                        if getattr(c, "elem_id", None) == "native-condition-sequence")
        amount = next(c for c in app.blocks.values()
                      if getattr(c, "elem_id", None) == "native-action-amount")
        by_name = {getattr(f.fn, "__name__", ""): f for f in app.fns.values()}
        direct = by_name["native_choose_sequence"]
        self.assertEqual(direct.targets, [(sequence._id, "change")])
        self.assertEqual(direct.concurrency_id, "native-step-editor")
        self.assertEqual(direct.concurrency_limit, 1)
        self.assertIn(amount, direct.outputs)
        condition_selection = next(c for c in app.blocks.values()
                                   if getattr(c, "elem_id", None) == "native-condition-selection")
        self.assertIn(condition_selection, direct.outputs)
        self.assertNotIn((sequence._id, "change"), by_name["native_condition_update"].targets)
        self.assertTrue(all(event == "input" for _, event in by_name["native_step_update"].targets))

    def test_choose_sequence_sets_amount_and_summary_together(self):
        import gradio as gr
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
        context = by_field["native-action-step-selection"]
        self.assertEqual(context, "Service / StatusPanel / Open / Schritt 1")
        # A selection emitted by a publish already owns this form. It must
        # not reset the draft or snap the author back to the first step.
        updater = next(f for f in app.fns.values()
                       if getattr(f.fn, "__name__", "") == "native_condition_update")
        loaded_condition = next(value for control, value in zip(select.outputs, chosen, strict=True)
                                if control is updater.inputs[3])
        self.assertEqual(loaded_condition[0], "Service|StatusPanel|Open")
        stayed = select.fn(raw, "Service|StatusPanel|Open", "Service",
                           ("Service|StatusPanel|Open", 1, chosen[-2][2]), loaded_condition)
        self.assertEqual(stayed, (gr.skip(),) * len(chosen))
        refreshed = select.fn(raw, "Service|StatusPanel|Open", "Service", chosen[-2], None)
        self.assertEqual(action_amount(select, refreshed), gr.skip())
        switched = select.fn(raw, "Service|AlarmPanel|Close", "Service", chosen[-2], loaded_condition)
        self.assertEqual(action_amount(select, switched), 1)

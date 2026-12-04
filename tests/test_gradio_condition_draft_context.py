"""Check the real condition callbacks without requiring a running browser."""

import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_condition_fields
from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices
from station_assigned_walkbox_fixture_contract import prepare


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ConditionDraftContextTest(unittest.TestCase):
    def test_identical_refresh_keeps_pending_edit_and_stale_controls_cannot_save(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                   "Objektzustand setzen", None, None, "StatusPanel", 0)
        app = make_app()
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn for entry in app.fns.values()}
        identity = "Service|StatusPanel|Open"
        report = callbacks["native_condition_update"](raw, identity, "Service", None, None)
        self.assertEqual(report[-1], "Service / StatusPanel / Open")
        loaded = report[-2]
        target = "native:actor-on-walkbox:SpeakerRobot"
        box = walkbox_condition_choices(parse_document(raw), "Service")[1][1]
        repeated = callbacks["native_condition_update"](raw, identity, "Service", loaded, box)
        self.assertEqual(repeated, (gr.skip(),) * len(report))
        save = callbacks["native_condition_save_form"]
        newer = save(raw, identity, target, box, loaded, 1, "==", None, 0, "==", "and")[0]
        self.assertEqual(sequence_condition_fields(newer, f"{identity}|{target}:2|1"),(target+":2",1))
        for bad_target, wrong_context in ((None, loaded), (target, None)):
            with self.subTest(target=bad_target, loaded=wrong_context is not None), self.assertRaises(gr.Error):
                save(raw, identity, bad_target, box, wrong_context, 1, "==", None, 0, "==", "and")

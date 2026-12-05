"""Loading a combined project publishes the chosen object's Use form atomically."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import author_use_consumption
from test_multiple_use_rules import authored_use_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class CombinedProjectUseFormTest(unittest.TestCase):
    def test_load_returns_source_choices_and_answer_with_selected_target(self):
        from adventure_studio.studio_gradio import make_app

        story, native = authored_use_project()
        native = author_use_consumption(native, "Workshop", "Console", True, item_id="TokenB")
        app = make_app()
        ids = {component["props"].get("elem_id"): component["id"]
               for component in app.config["components"]}
        load, = [event for event in app.config["dependencies"]
                 if any(component == ids["studio-project-file"] and event_name == "change"
                        for component, event_name in event["targets"])]

        with tempfile.TemporaryDirectory() as work:
            file = Path(work) / "loaded.studio.json"
            file.write_text(canonical_studio_project(story, native), encoding="utf-8")
            output = dict(zip(load["outputs"], app.fns[load["id"]].fn(str(file)), strict=True))

        self.assertEqual(output[ids["native-room"]]["value"], "Workshop")
        self.assertEqual(output[ids["native-hotspot"]]["value"], "Console")
        self.assertIn(ids["native-use-source"], output,
                      "Loading relied on a second asynchronous frontend refresh for the Use form")
        source = output[ids["native-use-source"]]
        defaults = {"TokenA": "First token accepted.", "TokenB": "Second token accepted."}
        self.assertIn(source["value"], defaults)
        self.assertEqual(output[ids["native-use-response"]], defaults[source["value"]])
        self.assertIn(("Workshop: TokenA", "TokenA"), source["choices"])
        self.assertIn(("Workshop: TokenB", "TokenB"), source["choices"])
        summary_id = ids["native-use-consumptions"]
        self.assertIn(summary_id, output, "Load must deliver the inventory summary with the selected form")
        self.assertEqual(set(output[summary_id].splitlines()), {
            "Workshop: TokenA → Console (behalten)",
            "Workshop: TokenB → Console (verbrauchen)",
            "Workshop: FinishKey → DoorLocalFinish (behalten)",
        })

        # The source picker resolves committed user choices without waiting
        # for the server. Programmatic select updates do not reset drafts.
        change, = [event for event in app.config["dependencies"]
                   if any(component == ids["native-use-source"] and name in ("change", "input")
                          for component, name in event["targets"])]
        self.assertIn((ids["native-use-source"], "input"), change["targets"])
        self.assertFalse(change["queue"])
        self.assertIsNone(app.fns[change["id"]].fn)
        self.assertEqual(change["outputs"], [ids["native-use-response"]])
        room, target, choices, answers = json.loads(output[change["inputs"][3]])
        self.assertEqual((room, target), ("Workshop", "Console"))
        self.assertEqual(dict(answers), defaults)
        self.assertEqual(dict(choices)["Workshop: TokenB"], "TokenB")

        # A redundant dependency refresh on load must not cover an already
        # usable form with a blocking progress layer.
        refresh, = [event for event in app.config["dependencies"]
                    if getattr(app.fns[event["id"]].fn, "__name__", "") == "native_use_fields"]
        self.assertEqual(refresh["show_progress"], "hidden")
        snapshot = output[change["inputs"][3]]
        refresh_callback = app.fns[refresh["id"]].fn
        import gradio as gr
        self.assertEqual(refresh_callback(native, "Workshop", "Console", "TokenB", snapshot),
                         (gr.skip(), gr.skip(), gr.skip()))

        # A use edit publishes the result and its inventory summary together.
        # The author's feedback must not depend on a second project callback.
        def click(control, *values):
            event, = [event for event in app.config["dependencies"]
                      if any(component == ids[control] and name == "click"
                             for component, name in event["targets"])]
            result = app.fns[event["id"]].fn(*values)
            outputs = dict(zip(event["outputs"], result, strict=True))
            self.assertIn(summary_id, outputs)
            self.assertEqual(event["show_progress"], "minimal")
            self.assertEqual(event["show_progress_on"], [summary_id])
            for unrelated in ("native-room", "native-hotspot", "native-action-kind", "native-condition-sequence"):
                self.assertNotIn(ids[unrelated], outputs,
                                 f"{control} must not reset {unrelated} when only a Use rule changes")
            return result[0], outputs[summary_id]

        raw, updated_summary = click("native-use-save", native, "Workshop", "Console",
                                     "TokenB", "A different answer.")
        self.assertIn("Workshop: TokenB → Console (verbrauchen)", updated_summary)
        raw, updated_summary = click("native-use-keep", raw, "Workshop", "Console", "TokenB")
        self.assertIn("Workshop: TokenA → Console (behalten)", updated_summary)
        self.assertIn("Workshop: TokenB → Console (behalten)", updated_summary)
        raw, updated_summary = click("native-use-consume", raw, "Workshop", "Console", "TokenB")
        self.assertIn("Workshop: TokenB → Console (verbrauchen)", updated_summary)
        _, updated_summary = click("native-use-remove", raw, "Workshop", "Console", "TokenB")
        self.assertNotIn("TokenB", updated_summary)
        self.assertIn("Workshop: TokenA → Console (behalten)", updated_summary)

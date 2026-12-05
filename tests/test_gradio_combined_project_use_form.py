"""Loading a combined project publishes the chosen object's Use form atomically."""
import importlib.util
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

        # Mouse and keyboard selections publish the settled dropdown value.
        changes = [event for event in app.config["dependencies"]
                   if any(component == ids["native-use-source"] and event_name == "change"
                          for component, event_name in event["targets"])]
        self.assertEqual(len(changes), 1)
        change = changes[0]
        self.assertFalse(change["queue"], "An in-memory answer should not wait in the project queue")
        callback = app.fns[change["id"]].fn
        context = output[change["outputs"][1]]
        different = "TokenB" if source["value"] == "TokenA" else "TokenA"
        answer, updated = callback("Workshop", "Console", different, context)
        self.assertEqual(answer["value"], defaults[different])
        import gradio as gr
        self.assertEqual(callback("Workshop", "Console", different, updated), (gr.skip(), gr.skip()))
        self.assertEqual(callback("Workshop", "DoorLocalFinish", different, updated),
                         (gr.skip(), gr.skip()))

        # A redundant dependency refresh on load must not cover an already
        # usable form with a blocking progress layer.
        refresh, = [event for event in app.config["dependencies"]
                    if getattr(app.fns[event["id"]].fn, "__name__", "") == "native_use_fields"]
        self.assertEqual(refresh["show_progress"], "hidden")

        # A use edit publishes the result and its inventory summary together.
        # The author's feedback must not depend on a second project callback.
        def click(control, *values):
            event, = [event for event in app.config["dependencies"]
                      if any(component == ids[control] and name == "click"
                             for component, name in event["targets"])]
            result = app.fns[event["id"]].fn(*values)
            outputs = dict(zip(event["outputs"], result, strict=True))
            self.assertIn(summary_id, outputs)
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

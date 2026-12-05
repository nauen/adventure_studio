"""Loading a combined project publishes the chosen object's Use form atomically."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project
from adventure_studio.studio_sequences import author_use_rule, compose_story_project
from test_multiple_use_rules import use_story


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class CombinedProjectUseFormTest(unittest.TestCase):
    def test_load_returns_source_choices_and_answer_with_selected_target(self):
        from adventure_studio.studio_gradio import make_app

        story = canonical_story_json(use_story())
        native = author_use_rule(compose_story_project(story), "Workshop", "Console",
                                 "TokenA", "First token accepted.")
        native = author_use_rule(native, "Workshop", "Console", "TokenB", "Second token accepted.")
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

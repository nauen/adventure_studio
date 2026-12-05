"""Contract for the Lighthouse rename controls in the ordinary editor."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ObjectRenameFormTest(unittest.TestCase):
    def test_normal_action_offers_only_a_room_object_and_its_new_name(self):
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        app = make_app()
        components = {item["props"].get("elem_id"): item for item in app.config["components"]}
        kind = "Objekt umbenennen"
        self.assertIn((kind, kind), map(tuple, components["native-action-kind"]["props"]["choices"]))

        def binding(name):
            dep, = [dep for dep in app.config["dependencies"]
                    if getattr(app.fns[dep["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        labels, describe = binding("native_action_labels")
        outputs = dict(zip(labels["outputs"], describe(kind), strict=True))
        self.assertEqual(outputs[components["native-action-subtitle"]["id"]]["label"], "Neuer Objektname")
        self.assertEqual(outputs[components["native-action-target"]["id"]]["label"], "Objekt im Raum")
        for field in ("native-action-amount", "native-action-x", "native-action-y",
                      "native-action-actor", "native-action-animation"):
            self.assertFalse(outputs[components[field]["id"]]["visible"], field)

        _, target_choices = binding("refresh_action_target_options")
        target = target_choices(native, "Harbor", kind, "Workshop")
        self.assertIsNone(target["value"])
        self.assertEqual(dict(target["choices"]), {
            "Hafenmeisterin": "HarborMaster", "Werkstattschluessel": "WorkshopKey",
            "Notiz": "HarborNote", "the exit": "Door",
        })

"""Contract for the Lighthouse rename controls in the ordinary editor."""
from dataclasses import replace
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_project import canonical_json, parse_document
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
        object_target = outputs[components["native-action-target"]["id"]]
        self.assertEqual(object_target["label"], "Objekt im Raum")
        self.assertFalse(object_target["allow_custom_value"])
        for field in ("native-action-amount", "native-action-x", "native-action-y",
                      "native-action-actor", "native-action-animation", "native-action-face-direction"):
            self.assertFalse(outputs[components[field]["id"]]["visible"], field)

        _, target_choices = binding("refresh_action_target_options")
        target = target_choices(native, "Harbor", kind, "Workshop")
        self.assertIsNone(target["value"])
        self.assertEqual(dict(target["choices"]), {
            "Hafenmeisterin": "HarborMaster", "Werkstattschluessel": "WorkshopKey",
            "Notiz": "HarborNote", "the exit": "Door",
        })

        # Titles are what authors see. Two objects may legitimately use the
        # same title, so only collisions need their identifiers displayed.
        document = parse_document(native)
        harbor = document.rooms[0]
        self.assertEqual(harbor.name, "Harbor")
        crowded_harbor = replace(harbor, hotspots=tuple(
            replace(obj, label="Notiz") if obj.id == "Door" else obj
            for obj in harbor.hotspots
        ))
        crowded = canonical_json(replace(document, rooms=(crowded_harbor, *document.rooms[1:])))
        choices = dict(target_choices(crowded, "Harbor", kind, "HarborNote")["choices"])
        self.assertEqual(choices["Notiz (HarborNote)"], "HarborNote")
        self.assertEqual(choices["Notiz (Door)"], "Door")
        self.assertEqual(choices["Hafenmeisterin"], "HarborMaster")

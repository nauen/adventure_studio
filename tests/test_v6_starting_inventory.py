"""Existing inventory objects can be owned and usable from a new game."""
import json
from pathlib import Path
import unittest

from adventure_studio.scumm_bootstrap import inject_starting_inventory
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

STATION = Path(__file__).resolve().parents[1] / "examples" / "station_story.json"


class StartingInventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = canonical_studio_project(STATION.read_text())
        cls.story, cls.native = parse_studio_project(cls.baseline)

    def test_bootstrap_picks_up_each_item_before_the_first_room_and_preserves_noop(self):
        boot = "setupActors();\n        startRoom(Control);"
        header = "room Service;\n"
        self.assertEqual(inject_starting_inventory(boot, header, "Control", ()), (boot, header))
        actual, declarations = inject_starting_inventory(
            boot, header, "Control", ("Service::Relay", "Control::Tool"))
        self.assertEqual(actual, "setupActors();\n        pickupObject(Service::Relay,Service);\n"
                                 "        setObjectState(Service::Relay,0);\n"
                                 "        pickupObject(Control::Tool,Control);\n"
                                 "        setObjectState(Control::Tool,0);\n        startRoom(Control);")
        self.assertEqual(declarations.count("room Service;"), 1)
        self.assertIn("object Service::Relay;", declarations)
        self.assertIn("object Control::Tool;", declarations)
        self.assertIn("room Control;", declarations)

    def test_round_trip_and_story_refresh_keep_qualified_selection_in_order(self):
        doc = json.loads(self.baseline)
        items = ["Service::Relay", "Control::Tool"]
        doc["native"]["starting_inventory"] = items
        story, native = parse_studio_project(json.dumps(doc))
        self.assertEqual(parse_document(native).starting_inventory, tuple(items))
        self.assertEqual(json.loads(canonical_studio_project(story, native))["native"]["starting_inventory"], items)
        edited = json.loads(story)
        edited["story"]["chapters"][0]["title"] += " (bearbeitet)"
        self.assertEqual(parse_document(compose_story_project(json.dumps(edited), native)).starting_inventory,
                         tuple(items))
        self.assertEqual(parse_document(native).rooms, parse_document(self.native).rooms)

    def test_default_and_explicit_clear_keep_old_project_unchanged(self):
        doc = json.loads(self.baseline)
        self.assertNotIn("starting_inventory", doc["native"])
        doc["native"]["starting_inventory"] = []
        self.assertEqual(canonical_studio_project(*parse_studio_project(json.dumps(doc))), self.baseline)

    def test_stale_duplicate_or_non_pickup_selections_are_rejected(self):
        for value in (["Service::Relay", "Service::Relay"], ["Control::Relay"],
                      ["Service::AlarmPanel"], ["Relay"], [{"room": "Service"}], 42):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Startinventar"):
                doc = json.loads(self.native)
                doc["starting_inventory"] = value
                parse_document(json.dumps(doc))

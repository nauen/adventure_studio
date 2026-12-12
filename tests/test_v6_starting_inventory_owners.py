"""A native starting item belongs to exactly one authored figure."""
import json
from pathlib import Path
import tempfile
import unittest

from adventure_studio.scumm_bootstrap import inject_starting_inventory
from adventure_studio.scumm_project import assign_starting_inventory, canonical_json, parse_document, starting_inventory_for
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_station import EXAMPLE, author_project


class StartingInventoryOwnersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.original = json.loads(cls.raw)

    def test_existing_starting_items_can_be_assigned_to_a_named_figure(self):
        data = {**self.original, "starting_inventory": ["Control::Tool", "Service::Relay"],
                "starting_inventory_owners": {"Service::Relay": "SpeakerPilot"}}
        doc = parse_document(json.dumps(data))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        combined = canonical_studio_project(self.story, canonical_json(doc))
        story, native = parse_studio_project(combined)
        edited = json.loads(story)
        edited["story"]["chapters"][0]["title"] += " (bearbeitet)"
        reopened = parse_document(compose_story_project(json.dumps(edited), native))
        self.assertEqual(reopened.starting_inventory, ("Control::Tool", "Service::Relay"))
        self.assertEqual(dict(reopened.starting_inventory_owners), {"Service::Relay": "SpeakerPilot"})

    def test_stock_boot_picks_resource_then_assigns_its_owner_before_first_room(self):
        boot = "setupActors();\n        startRoom(Control);"
        code, header = inject_starting_inventory(boot, "actor SpeakerPilot;\n", "Control",
                                               ("Control::Tool", "Service::Relay"),
                                               {"Service::Relay": "SpeakerPilot"})
        self.assertIn("object Service::Relay;", header)
        self.assertIn("pickupObject(Control::Tool,Control);", code)
        self.assertNotIn("setObjectOwner(Control::Tool", code)
        self.assertRegex(code, r"(?s)pickupObject\(Service::Relay,Service\);"
                               r".*setObjectOwner\(Service::Relay,SpeakerPilot\);.*startRoom\(Control\);")

    def test_one_figures_edit_or_clear_preserves_the_other_figure(self):
        doc = parse_document(self.raw)
        previous = assign_starting_inventory(doc, "", ["Control::Tool"])
        both = assign_starting_inventory(previous, "SpeakerPilot", ["Service::Relay"])
        self.assertEqual(starting_inventory_for(both), ("Control::Tool",))
        self.assertEqual(starting_inventory_for(both, "SpeakerPilot"), ("Service::Relay",))
        with self.assertRaisesRegex(ValueError, "schon einer anderen Figur"):
            assign_starting_inventory(both, "SpeakerPilot", ["Control::Tool"])
        self.assertEqual(assign_starting_inventory(both, "SpeakerPilot", []), previous)

    def test_assignments_cannot_point_to_unused_items_or_missing_figures(self):
        for owners in ({"Service::Relay": "SpeakerPilot"}, {"Control::Tool": "MissingActor"},
                       {"Control::Tool": []}, []):
            with self.subTest(owners=owners), self.assertRaisesRegex(ValueError, "Startinventar"):
                parse_document(json.dumps({**self.original, "starting_inventory": ["Control::Tool"],
                                           "starting_inventory_owners": owners}))

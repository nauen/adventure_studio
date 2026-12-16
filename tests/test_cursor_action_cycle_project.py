"""Known action names survive the ordinary Studio model; classic saves are unchanged."""
import json
from pathlib import Path
import unittest

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

STORY = (Path(__file__).resolve().parents[1] / "examples/mini_story.json").read_text()


class CursorCycleProjectTest(unittest.TestCase):
    def setUp(self):
        self.raw = compose_story_project(STORY)

    def test_existing_project_without_cursor_actions_keeps_its_exact_native_model(self):
        self.assertNotIn('"cursor_action_order":', self.raw)
        self.assertEqual(self.raw, canonical_json(parse_document(self.raw)))

    def test_named_action_order_survives_save_reopen_and_linked_story_recomposition(self):
        authored = json.loads(self.raw)
        authored["cursor_action_order"] = ["LookAt", "Open", "Use"]
        project = parse_document(json.dumps(authored))
        story, native = parse_studio_project(canonical_studio_project(STORY, canonical_json(project)))
        merged = parse_document(compose_story_project(story, native))
        self.assertEqual(merged.cursor_action_order, ("LookAt", "Open", "Use"))

    def test_rejects_duplicate_unknown_and_nonstrings_by_name(self):
        for order in (["Open", "Open"], ["DoesNotExist"], [2], "LookAt"):
            with self.subTest(order=order), self.assertRaisesRegex(ValueError, "Spielaktion|Zeiger"):
                edited = json.loads(self.raw)
                edited["cursor_action_order"] = order
                parse_document(json.dumps(edited))

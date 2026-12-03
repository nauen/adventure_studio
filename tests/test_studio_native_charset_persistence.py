import json
from dataclasses import replace
from pathlib import Path
import unittest

from adventure_studio.studio_native_charset_assignment import NativeCharsetAssignment
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

from test_studio_native_charset_assignment import valid_charset


class NativeCharsetPersistenceTest(unittest.TestCase):
    def setUp(self):
        story = Path(__file__).resolve().parents[1] / "examples" / "lighthouse_story.json"
        self.story = story.read_text(encoding="utf-8")
        self.before = compose_story_project(self.story)
        self.selection = NativeCharsetAssignment(valid_charset(), (("ä", 128),))

    def test_self_contained_project_keeps_font_and_all_other_fields(self):
        before = parse_document(self.before)
        authored = canonical_json(replace(before, custom_charset=self.selection))
        self.assertEqual(compose_story_project(self.story, authored), authored)
        saved = canonical_studio_project(self.story, authored)
        story, native = parse_studio_project(saved)
        restored = parse_document(native)
        self.assertEqual(restored.custom_charset, self.selection)
        self.assertEqual(replace(restored, custom_charset=None), before)
        self.assertEqual(canonical_studio_project(story, native), saved)

    def test_project_without_font_has_no_new_fields(self):
        self.assertNotIn("custom_charset", json.loads(self.before))
        self.assertNotIn("custom_charset", json.loads(canonical_studio_project(
            self.story, self.before))["native"])

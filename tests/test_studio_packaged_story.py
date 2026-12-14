"""Preserve the documented demo when the normal Studio runs from a wheel."""
from pathlib import Path
from unittest import TestCase

from adventure_studio.studio_gradio import EXAMPLE
from adventure_studio.story_document import parse_story_document


class PackagedStarterStoryTest(TestCase):
    def test_startup_story_is_packaged_and_matches_the_repository_example(self):
        self.assertEqual(EXAMPLE.parent.name, "adventure_studio")
        reference = Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json"
        self.assertEqual(EXAMPLE.read_bytes(), reference.read_bytes())
        self.assertTrue(parse_story_document(EXAMPLE.read_text(encoding="utf-8")).scenes)

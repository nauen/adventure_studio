"""The regular Studio start must not rely on an editable repository install."""
from pathlib import Path
from unittest import TestCase

from adventure_studio.studio_gradio import EXAMPLE
from adventure_studio.story_document import parse_story_document


class BundledStudioStoryTest(TestCase):
    def test_initial_story_is_valid_app_package_data(self):
        source = EXAMPLE.read_text(encoding="utf-8")
        story = parse_story_document(source)
        self.assertEqual(story.starting_scene_id, "Harbor")
        self.assertEqual(story.final_puzzle_id, "OpenArchive")

    def test_developer_fixture_does_not_drift_from_the_bundled_story(self):
        fixture = Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json"
        self.assertEqual(EXAMPLE.read_bytes(), fixture.read_bytes())

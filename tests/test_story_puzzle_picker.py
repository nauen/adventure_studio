"""Existing story IDs round-trip through ordinary label-based puzzle controls."""
from dataclasses import replace
from pathlib import Path
from unittest import TestCase

from adventure_studio.story import Item
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_gradio import puzzle_fields

MINI = Path(__file__).resolve().parents[1] / "examples/mini_story.json"


class PuzzlePickerTest(TestCase):
    def setUp(self):
        story = parse_story_document(MINI.read_text())
        extra = (Item("SpareKey", story.items[0].name, "Spare", "Harbor", keep_unreferenced=True),
                 Item("Pass", "Pass", "Different room", "Cellar", keep_unreferenced=True),
                 Item("Picture", "Picture", "Decoration", "Harbor", "decoration"))
        self.raw = canonical_story_json(replace(story, items=(*story.items, *extra)))

    def test_select_names_across_rooms_without_decorations_or_ambiguous_labels(self):
        _title, key, carried = puzzle_fields(self.raw, "Unlock")
        choices = {value: label for label, value in key["choices"]}
        self.assertEqual(set(choices), {"Key", "SpareKey", "Pass"})
        self.assertIn("Keller", choices["Pass"])
        self.assertNotEqual(choices["Key"], choices["SpareKey"])
        self.assertEqual(key["value"], "Key")
        self.assertNotIn("Key", dict((value, label) for label, value in carried["choices"]))
        self.assertEqual(carried["value"], [])

    def test_reopen_preserves_the_saved_key_and_ordered_remaining_objects(self):
        story = parse_story_document(self.raw)
        raw = canonical_story_json(replace(story, puzzles=(replace(story.puzzles[0],
                                                                    requires=("SpareKey", "Pass", "Key")),)))
        _, key, carried = puzzle_fields(raw, "Unlock")
        self.assertEqual(key["value"], "SpareKey")
        self.assertEqual(carried["value"], ["Pass", "Key"])

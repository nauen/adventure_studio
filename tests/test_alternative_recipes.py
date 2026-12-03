"""Alternative binary recipes must share the same Story and native semantics."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.core import execute
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Chapter, Item, Puzzle, Recipe, Scene, Story, compile_story, verify_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import add_inventory_recipe


def alternative_story():
    return Story(
        chapters=(Chapter("Intro", "Repair", "Find a working key"),),
        scenes=(Scene("Workshop", "Intro", "Workshop", "Repair the key"),),
        characters=(),
        items=tuple(Item(name, name, name, "Workshop", keep_unreferenced=True)
                    for name in ("Handle", "Wire", "Tape", "Spare", "Glue")) +
              (Item("Key", "Key", "Repaired key", "Workshop", "crafted"),),
        puzzles=(Puzzle("Finish", "Open the lock", "Workshop", ("Key",)),),
        recipes=(Recipe("WireRepair", "Repair with wire", ("Handle", "Wire"), "Key"),
                 Recipe("TapeRepair", "Repair with tape", ("Handle", "Tape"), "Key"),
                 Recipe("SpareRepair", "Repair spare parts", ("Spare", "Glue"), "Key")),
        starting_scene_id="Workshop", final_puzzle_id="Finish",
    )


def cycle_story():
    base = alternative_story()
    items = tuple(Item(name, name, name, "Workshop", keep_unreferenced=True)
                  for name in ("A", "B", "C", "D")) + (
                  Item("Key", "Key", "Key", "Workshop", "crafted"),
                  Item("Intermediate", "Intermediate", "Intermediate", "Workshop", "crafted"))
    recipes = (Recipe("Seed", "Make key", ("A", "B"), "Key"),
               Recipe("Convert", "Convert", ("Key", "C"), "Intermediate"),
               Recipe("Restore", "Restore", ("Intermediate", "D"), "Key"))
    story = replace(base, items=items, recipes=recipes)
    return story


class AlternativeRecipeTests(unittest.TestCase):
    def test_shared_operand_and_result_roundtrip_and_single_use_dispatch(self):
        story = alternative_story()
        self.assertTrue(verify_story(story))
        document = compile_story_to_scumm(story)
        raw = canonical_story_json(story)
        saved = canonical_studio_project(raw)
        _, reopened = parse_studio_project(saved)
        self.assertEqual(parse_document(reopened), document)
        self.assertEqual(parse_document(canonical_json(document)), document)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            export_document(document, directory)
            source = (directory / "Workshop.scc").read_text()
            handle = source.split("    object Handle {", 1)[1].split("\n    object ", 1)[0]
            self.assertEqual(handle.count("case Use:"), 1)
            self.assertIn("objB == Wire", handle)
            self.assertIn("objB == Tape", handle)
            self.assertIn("getObjectOwner(Key) != VAR_EGO", handle)
            self.assertEqual(source.count("    object Key {"), 1)

    def test_no_duplicate_result_or_ingredient_consumption(self):
        project = compile_story(alternative_story())
        for recipe in ("WireRepair", "TapeRepair", "SpareRepair"):
            with self.subTest(recipe=recipe):
                state = project.initial
                for item in ("Handle", "Wire", "Tape", "Spare", "Glue"):
                    state = execute(project, state, f"take:{item}")
                state = execute(project, state, f"combine:{recipe}")
                self.assertTrue(dict(state)["item.Key"])
                for other in ("WireRepair", "TapeRepair", "SpareRepair"):
                    with self.assertRaisesRegex(ValueError, "Action unavailable"):
                        execute(project, state, f"combine:{other}")
                self.assertTrue(dict(execute(project, state, "solve:Finish"))["puzzle.Finish"])

    def test_existing_result_can_be_selected_without_overwriting_metadata(self):
        story = alternative_story()
        initial = replace(story, recipes=story.recipes[:1])
        edit = add_inventory_recipe(canonical_story_json(initial), "TapeRepair",
                                    "Repair with tape", "Handle", "Tape", "Key", "", "")
        changed = parse_story_document(edit.story_json)
        self.assertEqual(changed.items, initial.items)
        self.assertEqual(changed.recipes, story.recipes[:2])
        self.assertFalse(edit.report.export_warning)

    def test_duplicate_unordered_pair_is_rejected(self):
        story = alternative_story()
        broken = replace(story, recipes=(*story.recipes,
                         Recipe("Duplicate", "Duplicate", ("Wire", "Handle"), "Key")))
        with self.assertRaisesRegex(ValueError, "[Aa]mbiguous|[Dd]uplicate"):
            verify_story(broken)

    def test_seeded_cycle_is_playable_but_closed_cycle_is_not(self):
        story = cycle_story()
        items, recipes = story.items, story.recipes
        self.assertTrue(verify_story(story))
        self.assertEqual(len(compile_story_to_scumm(story).rooms[0].combine_rules), 3)
        with self.assertRaisesRegex(ValueError, "Unplayable story"):
            verify_story(replace(story, recipes=recipes[1:]))
        with self.assertRaisesRegex(ValueError, "Unplayable story"):
            verify_story(replace(story, items=tuple(replace(i, keep_unreferenced=True)
                                                   if i.id == "Intermediate" else i
                                                   for i in items if i.id != "D"),
                                 recipes=recipes[:2]))


if __name__ == "__main__":
    unittest.main()

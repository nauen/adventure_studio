"""L10.1: distinct inventory operands share a native Use target."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import UseRule, scummc_room_source
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Chapter, Item, Placement, Puzzle, Scene, Story
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_use_rule, author_use_consumption, compose_story_project, append_sequence_step


def use_story():
    return Story(
        chapters=(Chapter("Intro", "Console", "Use different tokens"),),
        scenes=(Scene("Workshop", "Intro", "Workshop", "Try the console"),),
        characters=(),
        items=tuple(Item(name, name, name, "Workshop", keep_unreferenced=True)
                    for name in ("TokenA", "TokenB", "WrongToken", "FinishKey")) +
              (Item("Console", "Console", "Accepts tokens", "Workshop", "decoration"),),
        puzzles=(Puzzle("Finish", "Finish", "Workshop", ("FinishKey",)),),
        starting_scene_id="Workshop", final_puzzle_id="Finish",
        placements=tuple(Placement(name, 104 + 32*i, 100)
                         for i, name in enumerate(("TokenA", "TokenB", "WrongToken", "FinishKey", "Console"))),
    )


def authored_use_project():
    story = canonical_story_json(use_story())
    raw = compose_story_project(story)
    raw = author_use_rule(raw, "Workshop", "Console", "TokenA", "First token accepted.")
    raw = author_use_rule(raw, "Workshop", "Console", "TokenB", "Second token accepted.",
                          source_item_id="TokenB")
    return story, raw


class MultipleUseRuleTests(unittest.TestCase):
    def test_selective_authoring_and_roundtrip(self):
        story, raw = authored_use_project()
        room, = parse_document(raw).rooms
        rules = [r for r in room.use_rules if r.target_id == "Console"]
        self.assertEqual([r.item_id for r in rules], ["TokenA", "TokenB"])
        consumed = author_use_consumption(raw, "Workshop", "Console", True, item_id="TokenB")
        document = parse_document(consumed)
        rules = [r for r in document.rooms[0].use_rules if r.target_id == "Console"]
        self.assertEqual([r.consume_item for r in rules], [False, True])
        edited = author_use_rule(consumed, "Workshop", "Console", "TokenA", "Updated first.",
                                 source_item_id="TokenA")
        reopened_story, reopened_native = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(reopened_story, story)
        self.assertEqual(reopened_native, edited)
        self.assertEqual(compose_story_project(story, edited), edited)
        removed = author_use_rule(edited, "Workshop", "Console", None, source_item_id="TokenB")
        self.assertEqual([r.response for r in parse_document(removed).rooms[0].use_rules
                          if r.target_id == "Console"], ["Updated first."])
        with self.assertRaisesRegex(ValueError, "eindeutig|Inventargegenstand"):
            author_use_consumption(edited, "Workshop", "Console", True)
        with self.assertRaises(ValueError):
            author_use_rule(edited, "Workshop", "Console", None, source_item_id="WrongToken")

    def test_native_dispatch_has_one_case_and_distinct_guarded_branches(self):
        story, raw = authored_use_project()
        raw = author_use_consumption(raw, "Workshop", "Console", True, item_id="TokenB")
        room, = parse_document(raw).rooms
        source = scummc_room_source(room)
        segment = source.split("    object Console {", 1)[1].split("\n    object ", 1)[0]
        self.assertEqual(segment.count("case Use:"), 1)
        self.assertIn("if(objB == TokenA && getObjectOwner(TokenA) == VAR_EGO)", segment)
        self.assertIn("if(objB == TokenB && getObjectOwner(TokenB) == VAR_EGO)", segment)
        self.assertIn("setObjectOwner(TokenB, 0);", segment)
        self.assertNotIn("setObjectOwner(TokenA, 0);", segment)
        with TemporaryDirectory() as temporary:
            export_document(parse_document(raw), Path(temporary))
        duplicate = replace(room, use_rules=(*room.use_rules,
                            UseRule("TokenB", "Console", "Ambiguous.", authored=True)))
        with self.assertRaisesRegex(ValueError, "[Aa]mbiguous|[Dd]uplicate"):
            scummc_room_source(duplicate)

    def test_unqualified_success_sequence_cannot_be_silently_rebound(self):
        story = canonical_story_json(use_story())
        raw = compose_story_project(story)
        raw = author_use_rule(raw, "Workshop", "Console", "TokenA", "Accepted.")
        raw = append_sequence_step(raw, "Workshop", "Console", "Use", "Warten", None,
                                   None, None, 1)
        with self.assertRaisesRegex(ValueError, "Use"):
            author_use_rule(raw, "Workshop", "Console", "TokenB", "Other token.",
                            source_item_id="TokenB")


if __name__ == "__main__":
    unittest.main()

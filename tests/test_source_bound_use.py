"""L10.2a: success sequences belong to an explicit native Use operand."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, author_use_rule, author_use_consumption,
    compose_story_project, sequence_choices, set_sequence_condition,
)
from adventure_studio import studio_sequences
from adventure_studio.story_document import canonical_story_json
from adventure_studio.story import Item, Placement
from test_multiple_use_rules import authored_use_project, use_story


def source_bound_project():
    story, raw = authored_use_project()
    for item, seconds in (("TokenA", 1), ("TokenB", 2)):
        raw = append_sequence_step(raw, "Workshop", "Console", "Use", "Warten",
                                   None, None, None, seconds, use_item_id=item)
    raw = author_use_consumption(raw, "Workshop", "Console", True, item_id="TokenB")
    return story, raw


def source_bound_game():
    base = use_story()
    story = replace(base, items=(*base.items,
                    Item("RewardA", "RewardA", "First result", "Workshop", keep_unreferenced=True),
                    Item("RewardB", "RewardB", "Second result", "Workshop", keep_unreferenced=True)),
                    placements=(*base.placements, Placement("RewardA", 264, 100),
                                Placement("RewardB", 296, 100)))
    raw_story = canonical_story_json(story)
    raw = compose_story_project(raw_story)
    for item, reward in (("TokenA", "RewardA"), ("TokenB", "RewardB")):
        raw = author_use_rule(raw, "Workshop", "Console", item, f"{item} accepted.",
                              source_item_id=item)
        raw = author_use_consumption(raw, "Workshop", "Console", True, item_id=item)
        raw = append_sequence_step(raw, "Workshop", "Console", "Use",
                                   "Gegenstand aufnehmen", None, None, reward, None,
                                   use_item_id=item)
    raw = append_sequence_step(raw, "Workshop", "Console", "Use",
                               "Spielvariable setzen", None, None, "var:Enabled", 1,
                               use_item_id="TokenB")
    raw = set_sequence_condition(raw, "Workshop|Console|Use|item:TokenA", "var:Enabled", 1)
    return raw_story, raw


class SourceBoundUseTests(unittest.TestCase):
    def test_roundtrip_and_native_branch_isolation(self):
        story, raw = source_bound_project()
        a = "Workshop|Console|Use|item:TokenA"
        b = "Workshop|Console|Use|item:TokenB"
        self.assertIn(a, dict((value, title) for title, value in sequence_choices(raw)))
        self.assertIn(b, dict((value, title) for title, value in sequence_choices(raw)))
        raw = set_sequence_condition(raw, a, "var:Enabled", 1)
        self.assertEqual(parse_studio_project(canonical_studio_project(story, raw)), (story, raw))
        self.assertEqual(compose_story_project(story, raw), raw)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            document = parse_document(raw)
            export_document(document, directory)
            source = inject_interaction_sequences((directory / "Workshop.scc").read_text(),
                "Workshop", document.interaction_sequences, document.actors,
                document.costumes, document.rooms[0])
            segment = source.split("    object Console {", 1)[1].split("\n    object ", 1)[0]
            self.assertEqual(segment.count("case Use:"), 1)
            first, second = segment.split("if(objB == TokenB", 1)
            self.assertIn("ASGameVar_Enabled", first)
            self.assertNotIn("ASGameVar_Enabled", second)
            self.assertIn("delaySeconds(1);", first)
            self.assertNotIn("delaySeconds(2);", first)
            self.assertIn("delaySeconds(2);", second)
            self.assertIn("setObjectOwner(TokenB, 0);", second)
            self.assertNotIn("setObjectOwner(TokenB, 0);", first)

    def test_bind_legacy_then_add_other_source_and_reject_stale_mutations(self):
        story = canonical_story_json(use_story())
        raw = author_use_rule(compose_story_project(story), "Workshop", "Console",
                              "TokenA", "Accepted.")
        raw = append_sequence_step(raw, "Workshop", "Console", "Use", "Warten", None,
                                   None, None, 1)
        identity = "Workshop|Console|Use"
        with self.assertRaises(ValueError):
            studio_sequences.bind_use_sequence(raw, identity, "TokenB")
        inferred = studio_sequences.bind_use_sequence(raw, identity)
        raw = studio_sequences.bind_use_sequence(raw, identity, "TokenA")
        self.assertEqual(inferred, raw)
        raw = author_use_rule(raw, "Workshop", "Console", "TokenB", "Other token.",
                              source_item_id="TokenB")
        self.assertEqual(compose_story_project(story, raw), raw)
        with self.assertRaises(ValueError):
            author_use_rule(raw, "Workshop", "Console", None, source_item_id="TokenA")
        with self.assertRaises(ValueError):
            author_use_rule(raw, "Workshop", "Console", "WrongToken", "Changed.",
                            source_item_id="TokenA")
        with self.assertRaises(ValueError):
            append_sequence_step(raw, "Workshop", "Console", "Use", "Warten",
                                 None, None, None, 1)
        with self.assertRaises(ValueError):
            append_sequence_step(raw, "Workshop", "Console", "Open", "Warten",
                                 None, None, None, 1, use_item_id="TokenA")


if __name__ == "__main__":
    unittest.main()

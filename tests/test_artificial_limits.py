"""Authoring quantities must not inherit the original test fixture quotas."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.export_compatibility import assess_export
from adventure_studio.scumm_assets import CombineRule, RoomHotspot, TalkChoice, TalkRule, scummc_room_source
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Chapter, Character, Dialogue, DialogueChoice, DialogueNode, Item, Placement
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm

BASE = Path(__file__).resolve().parents[1] / "examples/mini_story_chain.json"


class ArtificialLimitTests(unittest.TestCase):
    def test_expanded_root_row_does_not_overlap_original_nested_row(self):
        from adventure_studio.studio_preview import dialogue_answer_position
        next_x, next_y = dialogue_answer_position(0, 100)
        for index in range(5):
            x, y = dialogue_answer_position(index, 120)
            self.assertFalse(x < next_x + 16 and next_x < x + 16
                             and y < next_y + 16 and next_y < y + 16)

    def test_multiple_chapters_many_objects_and_requirements_export_together(self):
        story = parse_story_document(BASE.read_text(encoding="utf-8"))
        extra = tuple(Item(f"Extra{i}", f"Extra {i}", "Another item", "Harbor",
                           keep_unreferenced=True) for i in range(8))
        decorations = tuple(Item(f"Decor{i}", f"Decor {i}", "Room prop", "Archive",
                                 "decoration") for i in range(12))
        story = replace(story,
            chapters=(*story.chapters, Chapter("Later", "Second chapter", "Another part")),
            scenes=(*story.scenes[:2], replace(story.scenes[2], chapter_id="Later")),
            items=(*story.items, *extra, *decorations),
            puzzles=(replace(story.puzzles[0], requires=("Key", *(i.id for i in extra[:4]))),
                     story.puzzles[1]),
            placements=tuple(Placement(item.id, 16 + (i % 5) * 24, 16 + (i // 5) * 24)
                             for i, item in enumerate(extra)))
        self.assertTrue(assess_export(story).exportable)
        document = parse_document(canonical_json(compile_story_to_scumm(story)))
        self.assertEqual(len([h for room in document.rooms for h in room.hotspots if h.pickup]), 10)
        self.assertEqual(len([h for h in document.rooms[2].hotspots if h.id.startswith("Decor")]), 12)
        self.assertEqual(document.rooms[0].use_rules[0].requires_inventory,
                         tuple(item.id for item in extra[:4]))
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            export_document(document, directory)
            source = (directory / "Harbor.scc").read_text()
            for item in extra[:4]:
                self.assertIn(f"getObjectOwner({item.id}) == VAR_EGO", source)
            self.assertTrue((directory / "Inv_Extra7.bmp").is_file())

    def test_many_dialogue_lines_and_choices_are_not_dropped(self):
        story = parse_story_document(BASE.read_text(encoding="utf-8"))
        nodes = tuple(DialogueNode(f"Line{i}", "Conversation", "Keeper", f"Line {i}.",
                                   f"Line{i+1}" if i < 17 else None) for i in range(18))
        choices = tuple(DialogueChoice(f"Choice{i}", "Line17", f"Answer {i}.", None)
                        for i in range(5))
        story = replace(story, characters=(Character("Keeper", "Keeper", "A keeper", "Harbor"),),
                        dialogues=(Dialogue("Conversation", "Harbor", "Line0"),),
                        dialogue_nodes=nodes, dialogue_choices=choices)
        self.assertTrue(assess_export(story).exportable)
        document = parse_document(canonical_json(compile_story_to_scumm(story)))
        room = document.rooms[0]
        rule, = room.talk_rules
        self.assertEqual(len(rule.opening_lines), 18)
        self.assertEqual(len(rule.choices), 5)
        answers = [h for h in room.hotspots if h.id in {c.object_id for c in rule.choices}]
        self.assertEqual(len({(h.x, h.y) for h in answers}), 5)
        self.assertTrue(all(h.x + h.width <= 320 and h.y + h.height <= 144 for h in answers))
        from adventure_studio.studio_service import scene_preview
        from adventure_studio.story_document import canonical_story_json

        _, _, _, _, markers = scene_preview(canonical_story_json(story), "Harbor")
        expected = [(h.label, h.x, h.y, h.width, h.height) for h in answers]
        self.assertEqual([m for m in markers if m[0].startswith("Answer ")], expected)
        source = scummc_room_source(room)
        for i in range(18):
            self.assertIn(f'"Line {i}."', source)
        for choice in rule.choices:
            self.assertIn(f"setObjectState({choice.object_id},1);", source)

    def test_native_json_has_no_sixteen_rule_or_requirement_quota(self):
        base = compile_story_to_scumm(parse_story_document(BASE.read_text(encoding="utf-8")))
        room = base.rooms[0]
        pickup = next(h for h in room.hotspots if h.pickup)
        ingredients = tuple(replace(pickup, id=f"Input{i}", label=f"Input {i}") for i in range(51))
        recipes = tuple(CombineRule(f"Input{i*3}", f"Input{i*3+1}", f"Input{i*3+2}",
                                    f"Recipe {i}.") for i in range(17))
        required = tuple(h.id for h in ingredients[:17])
        rule = replace(room.use_rules[0], requires_inventory=required)
        template = RoomHotspot("Speaker", "Speaker", "A speaker", 16, 16, 16, 16,
                               sprite_pixels=pickup.sprite_pixels)
        speakers = tuple(replace(template, id=f"Speaker{i}") for i in range(17))
        answers = tuple(replace(template, id=f"Answer{i}") for i in range(17))
        talk = tuple(TalkRule(s.id, ("Hello.",), (TalkChoice(a.id, "Bye.", ()),))
                     for s, a in zip(speakers, answers))
        room = replace(room, hotspots=(*room.hotspots, *ingredients, *speakers, *answers),
                       combine_rules=recipes, talk_rules=talk, use_rules=(rule,))
        document = replace(base, rooms=(room, *base.rooms[1:]))
        self.assertEqual(parse_document(canonical_json(document)), document)
        source = scummc_room_source(room)
        self.assertIn("script combine_16()", source)
        self.assertIn("getObjectOwner(Input16) == VAR_EGO", source)
        self.assertIn("object Speaker16", source)


if __name__ == "__main__":
    unittest.main()

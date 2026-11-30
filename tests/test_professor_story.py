"""PF01: notebook possession unlocks a genuine native dialogue choice."""
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.build_professor import author_project

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.story import validate_story, consolidate_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "professor_story.json"


class ProfessorStoryTests(unittest.TestCase):
    def test_notebook_unlocks_only_the_guarded_dialogue_option(self):
        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        raw = canonical_story_json(story)
        self.assertEqual(parse_story_document(raw), story)
        self.assertNotIn('"requires_inventory":[]', raw)
        for invalid in (("Missing",), ("Notebook", "Notebook"), ("",), None, "Notebook"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_story(replace(story, dialogue_choices=(
                    story.dialogue_choices[0],
                    replace(story.dialogue_choices[1], requires_inventory=invalid))))
        self.assertEqual(consolidate_story(story), (story, ()))
        with TemporaryDirectory() as directory:
            saved = author_project(raw, Path(directory))
        restored_story, restored_native = parse_studio_project(saved)
        composed = compose_story_project(restored_story, restored_native)
        self.assertEqual(canonical_studio_project(restored_story, composed), saved)
        document = parse_document(composed)
        office = document.rooms[0]
        self.assertTrue(any(h.id == "Notebook" and h.pickup for h in office.hotspots))
        open_choice, hint_choice = office.talk_rules[0].choices
        self.assertEqual(open_choice.requires_inventory, ())
        self.assertEqual(hint_choice.requires_inventory, ("Notebook",))
        source = scummc_room_source(office)
        speaker = source.split("object Assistant {", 1)[1].split("    object ", 1)[0]
        guarded = source.split(f"object {hint_choice.object_id} {{", 1)[1].split("    object ", 1)[0]
        self.assertIn(f"setObjectState({open_choice.object_id},1);", speaker)
        self.assertIn(f"if(getObjectOwner(Notebook) == VAR_EGO) setObjectState({hint_choice.object_id},1);", speaker)
        self.assertNotIn(f"\n            setObjectState({hint_choice.object_id},1);", speaker)
        self.assertIn("state = 0;", guarded)
        self.assertIn("if(getObjectOwner(Notebook) != VAR_EGO) return;", guarded)
        self.assertIn("if(getObjectState(objA) != 1) return;", guarded)
        self.assertLess(guarded.index("if(getObjectOwner(Notebook) != VAR_EGO) return;"),
                        guarded.index("Die Notiz fuehrt ins Archiv."))
        self.assertNotIn("setObjectOwner(Notebook,0)", guarded)
        self.assertTrue(all(r.authored_background for r in document.rooms))
        self.assertEqual(document.actors[0].talk_hotspot, "Assistant")

    def test_requirements_survive_authoring_and_foreign_inventory(self):
        from adventure_studio.studio_service import change_dialogue_choice, add_dialogue_choice
        from adventure_studio.story_protocol import parse_operations
        from adventure_studio.story_changes import edit_story
        import json
        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        raw = canonical_story_json(story)
        updated = change_dialogue_choice(raw, "AskNotebook", "Notiz?", "NotebookHint").story_json
        self.assertEqual(parse_story_document(updated).dialogue_choices[1].requires_inventory,
                         ("Notebook",))
        choice = json.loads(raw)["story"]["dialogue_choices"][1]
        operations = parse_operations(json.dumps({"operations": [
            {"op": "put", "kind": "dialogue_choice", "entity": choice}]}))
        self.assertEqual(edit_story(story, operations)[0], story)
        from adventure_studio.studio_catalog import story_catalog
        self.assertIn(("item", "Notebook", "dialogue_choice", "AskNotebook", "benötigt"),
                      story_catalog(raw).edges)
        extra = add_dialogue_choice(raw, "NotebookHint", "AskAgain", "Noch einmal?",
                                    "Greeting", ["Notebook"]).story_json
        deeper = parse_document(compose_story_project(extra)).rooms[0]
        self.assertEqual(deeper.talk_rules[0].stages[0].choices[0].requires_inventory,
                         ("Notebook",))
        self.assertIn("if(getObjectOwner(Notebook) == VAR_EGO) setObjectState(AnswerAssistantN2C1,1);",
                      scummc_room_source(deeper))
        foreign = replace(story, items=(replace(story.items[0], scene_id="Archive"),))
        native = parse_document(compose_story_project(canonical_story_json(foreign)))
        office = native.rooms[0]
        self.assertEqual(office.talk_rules[0].choices[1].requires_inventory, ("Archive::Notebook",))
        source = scummc_room_source(office)
        self.assertIn("object Archive::Notebook;", source)
        self.assertIn("getObjectOwner(Archive::Notebook) == VAR_EGO", source)
        from adventure_studio.scumm_project import canonical_json
        rule = office.talk_rules[0]
        for reference in ("Missing::Notebook", "Office::Notebook", "Archive::Missing"):
            invalid = replace(rule, choices=(rule.choices[0],
                              replace(rule.choices[1], requires_inventory=(reference,))))
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                canonical_json(replace(native, rooms=(replace(office, talk_rules=(invalid,)),
                                                      *native.rooms[1:])))


    def test_archive_comparison_uses_notebook_from_office_without_duplicate_or_consumption(self):
        from adventure_studio.story import Item, Puzzle, Placement
        from adventure_studio.scumm_project import export_document
        from adventure_studio.export_compatibility import assess_export
        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        story = replace(story,
            items=(*story.items, Item("ArchiveFragment", "Aktenfragment",
                                     "Eine Seite aus der Akte.", "Archive")),
            placements=(*story.placements, Placement("ArchiveFragment", 80, 100)),
            puzzles=(*story.puzzles, Puzzle("CompareArchive", "Die Spur zum Labor",
                                           "Archive", ("Notebook", "ArchiveFragment"))))
        for requirements in (("Notebook", "ArchiveFragment"),
                             ("ArchiveFragment", "Notebook")):
            with self.subTest(requirements=requirements), TemporaryDirectory() as temporary:
                revised = replace(story, puzzles=(*story.puzzles[:-1],
                                  replace(story.puzzles[-1], requires=requirements)))
                self.assertTrue(assess_export(revised).exportable)
                raw = canonical_story_json(revised)
                native = compose_story_project(raw)
                saved = canonical_studio_project(raw, native)
                restored_story, restored_native = parse_studio_project(saved)
                composed = compose_story_project(restored_story, restored_native)
                self.assertEqual(canonical_studio_project(restored_story, composed), saved)
                document = parse_document(composed)
                office, archive = document.rooms
                self.assertEqual([h.id for h in office.hotspots if h.pickup], ["Notebook"])
                self.assertEqual([h.id for h in archive.hotspots if h.pickup], ["ArchiveFragment"])
                rule = next(r for r in archive.use_rules if r.target_id == "DoorLocalCompareArchive")
                expected = tuple("Office::Notebook" if item == "Notebook" else item
                                 for item in requirements)
                self.assertEqual((rule.item_id, *rule.requires_inventory), expected)
                self.assertFalse(rule.consume_item)
                output = Path(temporary)
                export_document(document, output)
                source = (output / "Archive.scc").read_text(encoding="utf-8")
                self.assertIn("object Office::Notebook;", source)
                self.assertIn(f"objB == {expected[0]}", source)
                for item in expected:
                    self.assertIn(f"getObjectOwner({item}) == VAR_EGO", source)
                    self.assertNotIn(f"setObjectOwner({item}, 0)", source)
                self.assertIn("setObjectState(objA,2);", source)
                pickup = (output / "Office.scc").read_text(encoding="utf-8").split(
                    "object Notebook {", 1)[1].split("    object ", 1)[0]
                if requirements[0] == "Notebook":
                    self.assertIn("case Preposition:", pickup)
                self.assertEqual(set((output / "inventory-ids.txt").read_text().strip().split(",")),
                                 {"Notebook", "ArchiveFragment"})
                import json
                goal = json.loads((output / "game-goal.json").read_text())
                owner_room = office if expected[1] == "Office::Notebook" else archive
                item = next(h for h in owner_room.hotspots if h.id == requirements[1])
                self.assertIn({"item_id": item.id, "rgb": list(owner_room.palette[item.sprite_pixels[0]])},
                              goal["fixture_inventory_gates"])
                from adventure_studio.scumm_project import canonical_json
                for invalid in ("Missing::Notebook", "Archive::ArchiveFragment", "Office::Missing"):
                    broken = replace(rule, item_id=invalid)
                    with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                        canonical_json(replace(document, rooms=(office, replace(archive, use_rules=(broken,)))))


if __name__ == "__main__":
    unittest.main()

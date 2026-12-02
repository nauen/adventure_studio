import json
import unittest
from pathlib import Path

from adventure_studio.studio_service import (
    accept_proposal, add_decoration, change_item, change_puzzle, change_scene,
    describe_story, prepare_proposal, report_text, scene_preview, translation_draft, validate_translation_draft,
)
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm


SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story_chain.json").read_text(encoding="utf-8")


class StudioServiceTests(unittest.TestCase):
    def test_export_five_language_translation_draft_from_story(self):
        draft = json.loads(translation_draft(SAMPLE))
        self.assertEqual(draft["languages"], ["de", "en", "fr", "ja", "pl"])
        self.assertGreater(len(draft["lines"]), 0)
        self.assertTrue(any(line["id"].endswith(".label") for line in draft["lines"]))
        for line in draft["lines"]:
            self.assertIsInstance(line["translations"]["en"], str)
            self.assertIsNone(line["translations"]["de"])
        self.assertEqual(translation_draft(SAMPLE), translation_draft(SAMPLE))
        german = json.loads(translation_draft(SAMPLE, "de"))
        self.assertEqual(german["source_language"], "de")
        self.assertIsNone(german["lines"][0]["translations"]["en"])
        self.assertIsInstance(german["lines"][0]["translations"]["de"], str)

    def test_draft_preserves_authored_umlauts_and_accepts_validated_source(self):
        changed = change_item(SAMPLE, "Key", "Alter Schlüssel", "Ein rostiger Schlüssel")
        draft = json.loads(translation_draft(changed.story_json, "de"))
        key = next(line for line in draft["lines"]
                   if line["id"] == "room.harbor.object.key.label")
        self.assertEqual(key["translations"]["de"], "Alter Schlüssel")
        for line in draft["lines"]:
            source = line["translations"]["de"]
            for language in draft["languages"]:
                line["translations"][language] = source
        checked = validate_translation_draft(changed.story_json, json.dumps(draft, ensure_ascii=False))
        self.assertIn("Alter Schlüssel", checked)

    def test_completed_translations_require_story_and_charset_coverage(self):
        draft = json.loads(translation_draft(SAMPLE))
        for line in draft["lines"]:
            for language in draft["languages"]:
                line["translations"][language] = line["translations"]["en"]
        complete = json.dumps(draft, ensure_ascii=False)
        validated = validate_translation_draft(SAMPLE, complete)
        self.assertEqual(json.loads(validated), draft)
        changed = json.loads(complete)
        changed["lines"][0]["translations"]["en"] = "Wrong source"
        with self.assertRaisesRegex(ValueError, "Source translation differs"):
            validate_translation_draft(SAMPLE, json.dumps(changed))
        changed = json.loads(complete)
        changed["lines"].pop()
        with self.assertRaisesRegex(ValueError, "translation IDs mismatch"):
            validate_translation_draft(SAMPLE, json.dumps(changed))

    def test_scene_edit_is_validated_and_reports_exact_change(self):
        original = parse_story_document(SAMPLE)
        result = change_scene(SAMPLE, "Harbor", "Neuer Hafen", "Ein unruhiger Ort")
        updated = parse_story_document(result.story_json)
        self.assertEqual(updated.scenes[0].title, "Neuer Hafen")
        self.assertEqual(updated.scenes[0].description, "Ein unruhiger Ort")
        self.assertEqual(original.scenes[0].title, "Hafenhaus")
        self.assertIn("geändert: scene Harbor", report_text(result.report))
        self.assertEqual(change_scene(result.story_json, "Harbor", "Neuer Hafen", "Ein unruhiger Ort").report.changes, ())

    def test_item_change_and_new_fridge_decoration(self):
        renamed = change_item(SAMPLE, "Key", "Alter Schlüssel", "Liegt am Boden")
        result = add_decoration(renamed.story_json, "Harbor", "Fridge", "Kaputter Kühlschrank",
                                "Enthält eine verschimmelte Ananas")
        story = parse_story_document(result.story_json)
        fridge = next(item for item in story.items if item.id == "Fridge")
        self.assertEqual(fridge.role, "decoration")
        self.assertIn("hinzugefügt: item Fridge", report_text(result.report))
        width, height, pixels, palette, hotspots = scene_preview(result.story_json, "Harbor")
        self.assertEqual((width, height), (640, 200))
        self.assertEqual(len(pixels), width * height)
        self.assertTrue(any("Kuhlschrank" in label for label, *_ in hotspots))

    def test_more_than_four_decorations_export_and_remain_editable(self):
        current = SAMPLE
        for index in range(5):
            result = add_decoration(current, "Harbor", f"Decor{index}", f"Dekor {index}", "Dekoration")
            current = result.story_json
        story = parse_story_document(current)
        self.assertEqual(len([i for i in story.items if i.role == "decoration" and i.scene_id == "Harbor"]), 5)
        self.assertFalse(result.report.export_warning)
        room = compile_story_to_scumm(story).rooms[0]
        self.assertEqual(len([h for h in room.hotspots if h.id.startswith("Decor")]), 5)
        renamed = change_item(current, "Decor4", "Neue Dekoration", "Bleibt editierbar")
        self.assertIn("Neue Dekoration", renamed.story_json)
        self.assertFalse(renamed.report.export_warning)

    def test_rejects_invalid_edit_without_mutating_input(self):
        with self.assertRaises(ValueError):
            change_scene(SAMPLE, "Missing", "X", "Y")
        with self.assertRaises(ValueError):
            change_item(SAMPLE, "Key", "", "Y")
        with self.assertRaises(ValueError):
            add_decoration(SAMPLE, "Harbor", "../path", "X", "Y")
        with self.assertRaises(ValueError):
            add_decoration(SAMPLE, "Harbor", "Key", "X", "Y")
        self.assertTrue(describe_story(SAMPLE).playable_path)

    def test_puzzle_requirements_are_checked_against_story_solver(self):
        original = parse_story_document(SAMPLE)
        original_puzzle = original.puzzles[0]
        result = change_puzzle(SAMPLE, original_puzzle.id, "Tür mit Schlüssel", ("Key",))
        self.assertEqual(parse_story_document(result.story_json).puzzles[0].requires, ("Key",))
        self.assertEqual(describe_story(SAMPLE).puzzles[0][0], original_puzzle.id)
        with self.assertRaises(ValueError):
            change_puzzle(SAMPLE, original_puzzle.id, "Falsche Forderung", ("Missing",))

    def test_edit_free_passage_and_remove_last_gate_without_losing_items(self):
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.scumm_project import parse_document

        raw = (Path(__file__).resolve().parents[1] / "examples/room_graph_hub_story.json").read_text(
            encoding="utf-8")
        original = parse_story_document(raw)
        renamed = change_puzzle(raw, "Left", "Visit left room", ())
        self.assertFalse(renamed.report.export_warning)
        edited = change_puzzle(renamed.story_json, "Finish", "Free exit", ())
        self.assertFalse(edited.report.export_warning)
        story = parse_story_document(edited.story_json)
        self.assertEqual(story.placements, original.placements)
        self.assertEqual({i.id for i in story.items}, {"LeftKey", "RightKey"})
        self.assertTrue(all(i.keep_unreferenced for i in story.items))
        self.assertFalse(edited.report.consolidated)
        saved, native = parse_studio_project(canonical_studio_project(edited.story_json))
        self.assertEqual(saved, edited.story_json)
        hub = parse_document(native).rooms[0]
        self.assertEqual(hub.use_rules, ())
        self.assertEqual({h.label for h in hub.hotspots if h.exit_destination},
                         {"Free exit", "Visit left room", "Right passage"})
        self.assertTrue(all(h.open_sprite_pixels is None for h in hub.hotspots if h.exit_destination))
        self.assertEqual(next(p for p in story.puzzles if p.id == "Left").requires, ())

    def test_existing_lighthouse_recipe_edit_preserves_result_and_native_assets(self):
        from tempfile import TemporaryDirectory
        from examples.build_lighthouse import EXAMPLE, author_project
        from adventure_studio.studio_service import change_inventory_recipe
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import compose_story_project
        from adventure_studio.scumm_project import parse_document

        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        raw, native = parse_studio_project(saved)
        before = parse_story_document(raw)
        edit = change_inventory_recipe(raw, "RepairFuse", "Sicherung erfolgreich repariert.",
                                       "BrokenFuse", "Wire")
        proposal = prepare_proposal(raw, edit)
        updated = accept_proposal(raw, proposal)
        after = parse_story_document(updated)
        self.assertEqual(after.items, before.items)
        self.assertEqual(after.puzzles, before.puzzles)
        self.assertEqual(after.recipes[0].id, "RepairFuse")
        self.assertEqual(after.recipes[0].result_item_id, "RepairedFuse")
        self.assertEqual(after.recipes[0].ingredients, ("BrokenFuse", "Wire"))
        self.assertIn("geändert: recipe RepairFuse", report_text(edit.report))
        old = parse_document(compose_story_project(raw, native))
        new = parse_document(compose_story_project(updated, native))
        workshop = next(r for r in new.rooms if r.name == "Workshop")
        old_workshop = next(r for r in old.rooms if r.name == "Workshop")
        rule, = workshop.combine_rules
        self.assertEqual((rule.first_id, rule.second_id, rule.result_id, rule.response),
                         ("BrokenFuse", "Wire", "RepairedFuse", "Sicherung erfolgreich repariert."))
        self.assertEqual(workshop.walkboxes, old_workshop.walkboxes)
        self.assertEqual(workshop.use_rules, old_workshop.use_rules)
        self.assertEqual(workshop.pixels, old_workshop.pixels)
        self.assertEqual(new.actors, old.actors)
        self.assertEqual(new.costumes, old.costumes)
        self.assertEqual(change_inventory_recipe(updated, "RepairFuse", "Sicherung erfolgreich repariert.",
                                                "BrokenFuse", "Wire").report.changes, ())
        for recipe_id, title, first, second in (
                ("Missing", "Test", "Wire", "BrokenFuse"),
                ("RepairFuse", "", "Wire", "BrokenFuse"),
                ("RepairFuse", "Test", "Wire", "Wire"),
                ("RepairFuse", "Test", "Wire", "RepairedFuse"),
                ("RepairFuse", "Test", "Wire", "LightSwitch")):
            with self.subTest(recipe=recipe_id, first=first, second=second), self.assertRaises(ValueError):
                change_inventory_recipe(raw, recipe_id, title, first, second)

    def test_recipe_replacement_keeps_former_ingredient_as_optional_pickup(self):
        from adventure_studio.studio_service import add_room_item, change_inventory_recipe

        raw = (Path(__file__).resolve().parents[1] / "examples/lighthouse_story.json").read_text()
        raw = add_room_item(raw, "Workshop", "SpareWire", "Ersatzdraht", "Ein weiterer Draht",
                            "pickup").story_json
        before = parse_story_document(raw)
        edit = change_inventory_recipe(raw, "RepairFuse", "Repariert", "SpareWire", "BrokenFuse")
        after = parse_story_document(edit.story_json)
        self.assertEqual({i.id for i in after.items}, {i.id for i in before.items})
        self.assertTrue(next(i for i in after.items if i.id == "Wire").keep_unreferenced)
        self.assertEqual(after.placements, before.placements)
        self.assertEqual(after.recipes[0].result_item_id, "RepairedFuse")
        self.assertEqual(after.recipes[0].ingredients, ("SpareWire", "BrokenFuse"))
        self.assertEqual(edit.report.consolidated, ())

    def test_preview_must_be_confirmed_against_unchanged_base(self):
        edit = change_scene(SAMPLE, "Harbor", "Neuer Hafen", "Ein stilles Haus")
        proposal = prepare_proposal(SAMPLE, edit)
        self.assertEqual(accept_proposal(SAMPLE, proposal), edit.story_json)
        concurrent = change_item(SAMPLE, "Key", "Schlüssel", "Ein anderer Schlüssel")
        with self.assertRaisesRegex(ValueError, "changed since preview"):
            accept_proposal(concurrent.story_json, proposal)


if __name__ == "__main__":
    unittest.main()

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


def three_room_story():
    """Preserve the earlier focused PF01/PF02 scenarios as the reference grows."""
    story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
    return replace(story, scenes=tuple(s for s in story.scenes if s.id != "Labor"),
                   characters=tuple(c for c in story.characters if c.scene_id != "Labor"),
                   dialogues=tuple(d for d in story.dialogues if d.scene_id != "Labor"),
                   dialogue_nodes=tuple(n for n in story.dialogue_nodes
                                        if n.dialogue_id not in {"ProfessorTalk", "LabAssistantTalk"}),
                   items=tuple(i for i in story.items if i.id not in {"LabPass", "PublishResearch", "ProtectResearch"}),
                   placements=tuple(p for p in story.placements
                                    if p.item_id not in {"LabPass", "PublishResearch", "ProtectResearch"}),
                   puzzles=tuple(p for p in story.puzzles if p.id != "EnterLabor"),
                   final_puzzle_id="EnterCafe")


def pre_card_story():
    story = three_room_story()
    return replace(story, characters=tuple(c for c in story.characters if c.id != "Archivist"),
                   items=tuple(i for i in story.items if i.id != "ArchiveCard"),
                   placements=tuple(p for p in story.placements if p.item_id != "ArchiveCard"),
                   puzzles=tuple(replace(p, requires=tuple(i for i in p.requires if i != "ArchiveCard"))
                                 for p in story.puzzles),
                   dialogues=tuple(d for d in story.dialogues if d.id != "ArchivistTalk"),
                   dialogue_nodes=tuple(n for n in story.dialogue_nodes if n.dialogue_id != "ArchivistTalk"))


def archive_story():
    story = pre_card_story()
    return replace(story, scenes=tuple(s for s in story.scenes if s.id != "Cafe"),
                   characters=tuple(c for c in story.characters if c.scene_id != "Cafe"),
                   items=tuple(i for i in story.items if i.id != "Photo"),
                   placements=tuple(p for p in story.placements if p.item_id != "Photo"),
                   puzzles=tuple(p for p in story.puzzles if p.id != "EnterCafe"),
                   final_puzzle_id="EnterArchive",
                   dialogues=tuple(d for d in story.dialogues if d.scene_id != "Cafe"),
                   dialogue_nodes=tuple(n for n in story.dialogue_nodes if n.dialogue_id != "WitnessTalk"))


class ProfessorStoryTests(unittest.TestCase):
    def test_notebook_unlocks_only_the_guarded_dialogue_option(self):
        story = archive_story()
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
        story = archive_story()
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
        foreign = replace(story, items=(replace(story.items[0], scene_id="Archive"), *story.items[1:]))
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
        from adventure_studio.scumm_project import export_document
        from adventure_studio.export_compatibility import assess_export
        story = archive_story()
        for requirements in (("Notebook", "ArchiveFragment"),
                             ("ArchiveFragment", "Notebook")):
            with self.subTest(requirements=requirements), TemporaryDirectory() as temporary:
                revised = replace(story, puzzles=(*story.puzzles[:-1],
                                  replace(story.puzzles[-1], requires=requirements)))
                self.assertTrue(assess_export(revised).exportable)
                raw = canonical_story_json(revised)
                saved = author_project(raw, Path(temporary))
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


    def test_photo_can_be_shown_to_bound_witness_without_consumption_or_lost_dialogue(self):
        from adventure_studio.scumm_assets import UseRule
        from adventure_studio.scumm_bootstrap import inject_actor_talk_bindings
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_actors import set_actor_talk_target

        story = three_room_story()
        raw = canonical_story_json(story)
        native = compose_story_project(raw)
        native = set_actor_talk_target(native, "SpeakerWitness", "Cafe", "Witness")
        document = parse_document(native)
        cafe = document.rooms[-1]
        rule = UseRule("Office::Photo", "Witness", "Ich zeige das Foto.")
        # The existing typed UseRule must coexist with the Actor's Talk binding.
        # Neither the proxy state nor the player's original photo may change.
        with_use = replace(document, rooms=(*document.rooms[:-1],
                                            replace(cafe, use_rules=(rule,))))
        parsed = parse_document(canonical_json(with_use))
        source = scummc_room_source(parsed.rooms[-1])
        source = inject_actor_talk_bindings(source, "Cafe", parsed.actors)
        self.assertIn("actorObject[SpeakerWitness] = Witness;", source)
        self.assertIn("setObjectState(Witness,0);", source)
        witness = source.split("object Witness {", 1)[1].split("    object ", 1)[0]
        self.assertIn("case TalkTo:", witness)
        self.assertIn('actorSay(SpeakerWitness,"Was moechten Sie wissen?")', witness)
        use = witness.split("case Use:", 1)[1]
        self.assertIn("objB == Office::Photo && getObjectOwner(Office::Photo) == VAR_EGO", use)
        self.assertIn('egoSay("Ich zeige das Foto.")', use)
        self.assertNotIn("setObjectOwner(Office::Photo, 0)", use)
        self.assertNotIn("setObjectState(objA,", use)

        # The authoring path must not silently discard the additional Use
        # on Story regeneration, or allow a mutation of the hidden Actor proxy.
        from adventure_studio.studio_sequences import author_use_rule
        authored = author_use_rule(native, "Cafe", "Witness", "Office::Photo", "Ich zeige das Foto.")
        saved = canonical_studio_project(raw, authored)
        restored_story, restored_native = parse_studio_project(saved)
        composed = compose_story_project(restored_story, restored_native)
        self.assertEqual(canonical_studio_project(restored_story, composed), saved)
        authored_rule = parse_document(composed).rooms[-1].use_rules[0]
        self.assertEqual(authored_rule.item_id, "Office::Photo")
        self.assertTrue(authored_rule.authored)
        with TemporaryDirectory() as temporary:
            fixture = author_project(raw, Path(temporary))
            fixture_story, fixture_native = parse_studio_project(fixture)
            self.assertEqual(canonical_studio_project(fixture_story,
                             compose_story_project(fixture_story, fixture_native)), fixture)
            self.assertEqual(parse_document(fixture_native).rooms[-1].use_rules[0], authored_rule)
        edited = author_use_rule(composed, "Cafe", "Witness", "Office::Notebook", "Notiz gezeigt.")
        self.assertEqual(parse_document(edited).rooms[-1].use_rules[0].response, "Notiz gezeigt.")
        removed = author_use_rule(edited, "Cafe", "Witness", None)
        self.assertEqual(parse_document(compose_story_project(raw, removed)).rooms[-1].use_rules, ())
        with self.assertRaises(ValueError):
            author_use_rule(native, "Archive", "DoorLocalCompareArchive", "Office::Photo", "Fehler.")
        with self.assertRaises(ValueError):
            compose_story_project(canonical_story_json(replace(story,
                items=tuple(i for i in story.items if i.id != "Photo"),
                placements=tuple(p for p in story.placements if p.item_id != "Photo"))), composed)
        with self.assertRaises(ValueError):
            canonical_json(replace(with_use, rooms=(*with_use.rooms[:-1],
                replace(with_use.rooms[-1], use_rules=(replace(rule, hide_target=True),)))))
        with self.assertRaises(ValueError):
            author_use_rule(native, "Cafe", "Witness", "Office::Missing", "Fehler.")


    def test_only_successful_photo_use_records_persistent_witness_knowledge(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import SetGameVariableStep, game_variable_symbol
        from adventure_studio.studio_sequences import append_sequence_step, append_selected_sequence_step, author_use_rule

        story = three_room_story()
        raw = canonical_story_json(story)
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
        story_raw, native = parse_studio_project(saved)
        # Exercise the actual reference project, not a second synthetic game.
        self.assertEqual(len(parse_document(native).interaction_sequences), 4)
        saved = canonical_studio_project(story_raw, native)
        restored_story, restored = parse_studio_project(saved)
        composed = compose_story_project(restored_story, restored)
        self.assertEqual(canonical_studio_project(restored_story, composed), saved)
        document = parse_document(composed)
        cafe = document.rooms[-1]
        use_sequence = next(s for s in document.interaction_sequences if s.verb == "Use" and s.room == "Cafe")
        self.assertEqual(use_sequence.steps[0], SetGameVariableStep("WitnessHint", 1))
        source = inject_interaction_sequences(scummc_room_source(cafe), cafe.name,
                                              document.interaction_sequences,
                                              document.actors, document.costumes, cafe)
        witness = source.split("object Witness {", 1)[1].split("    object ", 1)[0]
        self.assertEqual(witness.count("case Use:"), 1)
        use = witness.split("case Use:", 1)[1]
        variable = game_variable_symbol("WitnessHint")
        guard = "if(objB == Office::Photo && getObjectOwner(Office::Photo) == VAR_EGO) {"
        guarded = use.split(guard, 1)[1].split("            }", 1)[0]
        self.assertIn('egoSay("Ich zeige das Foto.")', guarded)
        self.assertIn("waitForMessage();", guarded)
        self.assertIn(f"{variable} = 1;", guarded)
        self.assertIn('actorSay(SpeakerWitness,"Das ist der Professor. Er ist im Labor.")', guarded)
        self.assertLess(guarded.index("waitForMessage();"), guarded.index(f"{variable} = 1;"))
        self.assertEqual(source.count(f"{variable} = 1;"), 1)
        self.assertNotIn("setObjectOwner(Office::Photo, 0)", use)
        self.assertIn(f"if({variable} == 1)", witness)
        self.assertIn("Was moechten Sie wissen?", witness)
        with self.assertRaises(ValueError):
            append_sequence_step(composed, "Cafe", "Back3", "Use",
                                 "Spielvariable setzen", None, None, "var:WitnessHint", 1)
        with self.assertRaises(ValueError):
            author_use_rule(composed, "Cafe", "Witness", None)
        from adventure_studio.studio_sequences import set_sequence_condition, set_sequence_skippable
        guarded = set_sequence_condition(composed, "Cafe|Witness|Use", "var:WitnessHint", 1)
        guarded_sequence = next(s for s in parse_document(guarded).interaction_sequences
                                if s.room == "Cafe" and s.hotspot_id == "Witness" and s.verb == "Use")
        self.assertEqual((guarded_sequence.condition_variable, guarded_sequence.condition_state),
                         ("WitnessHint", 1))
        with self.assertRaises(ValueError):
            append_sequence_step(composed, "Cafe", "Witness", "Use",
                                 "Spielvariable setzen", None, None, "var:WitnessHint", 2,
                                 condition_target="var:WitnessHint", condition_state=1)
        with self.assertRaises(ValueError):
            append_selected_sequence_step(composed, "Cafe|Witness|Use", "Objektzustand setzen",
                                          None, None, "Witness", 1)
        with self.assertRaises(ValueError):
            append_selected_sequence_step(composed, "Cafe|Witness|Use", "Spiel beenden",
                                          None, None, None, None)
        skipped = parse_document(set_sequence_skippable(composed, "Cafe|Witness|Use", True))
        skipped_source = inject_interaction_sequences(scummc_room_source(cafe), cafe.name,
                    skipped.interaction_sequences, skipped.actors, skipped.costumes, cafe)
        self.assertIn("} override {", skipped_source)
        self.assertGreaterEqual(skipped_source.count(f"{variable} = 1;"), 2)
        modified = replace(story, puzzles=tuple(replace(p, requires=tuple(reversed(p.requires)))
                                               if p.id == "CompareArchive" else p for p in story.puzzles))
        with self.assertRaises(ValueError):
            compose_story_project(canonical_story_json(modified), composed)


    def test_fourth_pickup_archive_card_without_recipe_survives_native_authoring(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.scumm_project import export_document

        revised = three_room_story()
        self.assertFalse(revised.recipes)
        base = parse_document(compose_story_project(canonical_story_json(pre_card_story())))

        def pickup_colors(document):
            return {h.id: room.palette[h.sprite_pixels[0]]
                    for room in document.rooms for h in room.hotspots if h.pickup}

        original_colors = pickup_colors(base)
        self.assertTrue(assess_export(revised).exportable)
        raw = canonical_story_json(revised)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(raw, directory)
            restored_story, restored_native = parse_studio_project(saved)
            composed = compose_story_project(restored_story, restored_native)
            self.assertEqual(canonical_studio_project(restored_story, composed), saved)
            document = parse_document(composed)
            colors = pickup_colors(document)
            self.assertEqual({name: colors[name] for name in original_colors}, original_colors)
            self.assertEqual(set(colors), {*original_colors, "ArchiveCard"})
            self.assertEqual(len(set(colors.values())), 4)
            # The stock inventory renderer uses the active room palette,
            # including in rooms which never contained the original card.
            self.assertTrue(all(room.palette[9] == colors["ArchiveCard"] for room in document.rooms))
            archive = next(room for room in document.rooms if room.name == "Archive")
            self.assertTrue(archive.authored_background)
            archivist = next(h for h in archive.hotspots if h.id == "Archivist")
            self.assertEqual(archivist.talk_rewards, ("ArchiveCard",))
            source = scummc_room_source(archive)
            self.assertIn("if(getObjectOwner(ArchiveCard) == 0xF && getObjectState(ArchiveCard) == 0)", source)
            self.assertIn("pickupObject(ArchiveCard,VAR_ROOM);", source)
            self.assertIn("setObjectState(ArchiveCard,0);", source)
            self.assertNotIn("setObjectState(ArchiveCard,1);", source)
            self.assertIn("getObjectOwner(ArchiveCard) == VAR_EGO", source)
            card = source.split("object ArchiveCard {", 1)[1].split("    object ", 1)[0]
            self.assertIn("state = 0;", card)
            self.assertNotIn("case PickUp:", card)
            from adventure_studio.scumm_bootstrap import inject_interaction_sequences
            source = inject_interaction_sequences(source, archive.name, document.interaction_sequences,
                                                  document.actors, document.costumes, archive)
            guard = "if(objB == Office::Notebook && getObjectOwner(Office::Notebook) == VAR_EGO && getObjectOwner(ArchiveFragment) == VAR_EGO && getObjectOwner(ArchiveCard) == VAR_EGO) {"
            success = source.split(guard, 1)[1].split("            }", 1)[0]
            self.assertIn("ASGameVar_ArchiveHint = 1;", success)
            self.assertEqual(source.count("ASGameVar_ArchiveHint = 1;"), 1)
            self.assertIn("if(ASGameVar_ArchiveHint == 1)", source)
            self.assertIn("Die Akten fuehren ins Labor.", source)
            self.assertEqual(next(a for a in document.actors if a.id == "SpeakerArchivist").talk_hotspot,
                             "Archivist")
            output = directory / "resources"
            export_document(document, output)
            from PIL import Image
            with Image.open(output / "Inv_ArchiveCard.bmp") as icon:
                self.assertEqual(icon.getpixel((12, 0)), 9)
                self.assertEqual(tuple(icon.getpalette()[27:30]), colors["ArchiveCard"])
            for room in document.rooms:
                with Image.open(output / f"{room.name}.bmp") as background:
                    self.assertEqual(tuple(background.getpalette()[27:30]), colors["ArchiveCard"])
            self.assertEqual(set((output / "inventory-ids.txt").read_text().strip().split(",")), set(colors))

    def test_inventory_color_added_after_png_import_keeps_room_art_and_shared_export_icon(self):
        from adventure_studio.story import Item, Placement
        from adventure_studio.scumm_project import export_document
        from PIL import Image

        story = pre_card_story()
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(canonical_story_json(story), directory)
            _, native = parse_studio_project(saved)
            previous = parse_document(native)
            revised = replace(story, items=(*story.items,
                              Item("ExtraCard", "Karte", "Weitere Notiz", "Archive",
                                   keep_unreferenced=True)),
                              placements=(*story.placements, Placement("ExtraCard", 120, 64)))
            updated = parse_document(compose_story_project(canonical_story_json(revised), native))
            for old, new in zip(previous.rooms, updated.rooms):
                self.assertEqual(new.pixels, old.pixels)
                self.assertEqual(new.palette[:len(old.palette)], old.palette)
                self.assertTrue(new.authored_background)
            output = directory / "resources"
            export_document(updated, output)
            with Image.open(output / "Inv_ExtraCard.bmp") as icon:
                index = icon.getpixel((12, 0))
                color = tuple(icon.getpalette()[index * 3:index * 3 + 3])
            self.assertEqual(color, (245, 100, 60))
            for old in previous.rooms:
                with Image.open(output / f"{old.name}.bmp") as background:
                    self.assertEqual(tuple(background.getpalette()[index * 3:index * 3 + 3]), color)
                    self.assertEqual(background.tobytes(), old.pixels)
                    self.assertEqual(tuple(background.getpalette()[:len(old.palette) * 3]),
                                     tuple(value for rgb in old.palette for value in rgb))


    def test_either_learned_hint_guards_existing_native_labor_exit_without_bypass(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import (
            append_sequence_step, append_selected_sequence_step,
            set_sequence_condition,
        )

        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        raw = canonical_story_json(story)
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
        story_raw, native = parse_studio_project(saved)
        saved = canonical_studio_project(story_raw, native)
        restored_story, restored = parse_studio_project(saved)
        composed = compose_story_project(restored_story, restored)
        self.assertEqual(canonical_studio_project(restored_story, composed), saved)
        document = parse_document(composed)
        cafe = next(r for r in document.rooms if r.name == "Cafe")
        exit_hotspot = next(h for h in cafe.hotspots if h.id == "Door3")
        self.assertEqual(exit_hotspot.exit_destination, "Labor")
        self.assertEqual(exit_hotspot.arrival_position, (80, 104))
        laboratory = next(r for r in document.rooms if r.name == "Labor")
        self.assertTrue(laboratory.authored_background)
        self.assertTrue(any(h.exit_destination == "Cafe" for h in laboratory.hotspots))
        back_source = scummc_room_source(laboratory)
        self.assertIn("case WalkTo:\n            startRoom(Cafe);\n            return;", back_source)
        gate = next(s for s in document.interaction_sequences if s.verb == "WalkTo")
        self.assertEqual((gate.condition_variable, gate.condition_state,
                          gate.condition_second_target, gate.condition_second_value,
                          gate.condition_join),
                         ("ArchiveHint", 1, "var:WitnessHint", 1, "or"))
        source = inject_interaction_sequences(scummc_room_source(cafe), cafe.name,
                    document.interaction_sequences, document.actors, document.costumes, cafe)
        door = source.split("object Door3 {", 1)[1].split("    object ", 1)[0]
        self.assertEqual(door.count("case WalkTo:"), 1)
        self.assertEqual(source.count("startRoom(Labor);"), 1)
        guard = "if(!((ASGameVar_ArchiveHint == 1) || (ASGameVar_WitnessHint == 1))) return;"
        speech = 'egoSay("Ich kenne den Ort.")'
        self.assertLess(door.index(guard), door.index(speech))
        self.assertLess(door.index(speech), door.index("waitForMessage();"))
        self.assertLess(door.index("waitForMessage();"), door.index("ASArrivalX = 81;"))
        self.assertLess(door.index("ASArrivalY = 104;"), door.index("startRoom(Labor);"))
        for room in document.rooms:
            if room.name == "Cafe":
                continue
            self.assertNotIn("startRoom(Labor);", scummc_room_source(room))
        # A gate extends its existing transition instead of replacing its
        # destination or silently falling back to an unconditional walk.
        from adventure_studio.studio_sequences import sequence_choices
        guarded_id = next(value for _, value in sequence_choices(composed)
                          if value.startswith("Cafe|Door3|WalkTo|"))
        with self.assertRaises(ValueError):
            set_sequence_condition(composed, guarded_id, None, None)
        with self.assertRaises(ValueError):
            append_sequence_step(composed, "Cafe", "Witness", "WalkTo",
                    "Warten", None, None, None, 1,
                    condition_target="var:ArchiveHint", condition_state=1)
        with self.assertRaises(ValueError):
            append_sequence_step(composed, "Cafe", "Door3", "WalkTo",
                    "Warten", None, None, None, 1,
                    condition_target="var:WitnessHint", condition_state=0)
        with self.assertRaises(ValueError):
            append_selected_sequence_step(composed, guarded_id, "Raum wechseln",
                                          None, None, "Labor", None)
        with self.assertRaises(ValueError):
            append_selected_sequence_step(composed, guarded_id, "Spiel beenden",
                                          None, None, None, None)
        with self.assertRaises(ValueError):
            append_sequence_step(composed, "Cafe", "Back3", "WalkTo",
                                 "Warten", None, None, None, 1)




    def test_pass_is_one_object_available_from_archive_or_witness_and_required_at_exit(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import set_sequence_inventory_requirements
        from adventure_studio.scumm_project import PickupObjectStep

        raw = EXAMPLE.read_text(encoding="utf-8")
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
        story, native = parse_studio_project(saved)
        composed = compose_story_project(story, native)
        self.assertEqual(canonical_studio_project(story, composed), saved)
        document = parse_document(composed)
        archive = next(r for r in document.rooms if r.name == "Archive")
        cafe = next(r for r in document.rooms if r.name == "Cafe")
        self.assertEqual([(r.name, h.id) for r in document.rooms for h in r.hotspots
                          if h.id == "LabPass" and h.pickup], [("Archive", "LabPass")])
        self.assertIn("case PickUp:", scummc_room_source(archive).split("object LabPass {", 1)[1]
                      .split("    object ", 1)[0])
        self.assertEqual(next(h for h in archive.hotspots if h.id == "LabPass").x, 144)
        witness = next(s for s in document.interaction_sequences
                       if s.room == "Cafe" and s.hotspot_id == "Witness" and s.verb == "TalkTo")
        self.assertIn(PickupObjectStep("Archive::LabPass"), witness.steps)
        gate = next(s for s in document.interaction_sequences if s.verb == "WalkTo")
        self.assertEqual(gate.requires_inventory, ("Archive::LabPass",))
        source = inject_interaction_sequences(scummc_room_source(cafe), cafe.name,
                    document.interaction_sequences, document.actors, document.costumes, cafe)
        self.assertIn("object Archive::LabPass;", source)
        self.assertIn("if(getObjectOwner(Archive::LabPass) != VAR_EGO) pickupObject(Archive::LabPass,Archive);", source)
        door = source.split("object Door3 {", 1)[1].split("    object ", 1)[0]
        self.assertLess(door.index("if(getObjectOwner(Archive::LabPass) != VAR_EGO) return;"),
                        door.index("startRoom(Labor);"))
        self.assertIn("if(!((ASGameVar_ArchiveHint == 1) || (ASGameVar_WitnessHint == 1))) return;", door)
        from adventure_studio.studio_sequences import sequence_choices
        identity = next(value for _, value in sequence_choices(composed) if "|WalkTo|" in value)
        for required in ([], ["Archive::LabPass", "Office::Photo"]):
            edited = set_sequence_inventory_requirements(composed, identity, required)
            restored = next(s for s in parse_document(edited).interaction_sequences if s.verb == "WalkTo")
            self.assertEqual(restored.requires_inventory, tuple(required))
            self.assertEqual(restored.condition_second_target, "var:WitnessHint")
        for invalid in (["Archive::Missing"], ["Archive::LabPass", "Archive::LabPass"], ["LabPass"], ["Cafe::Witness"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                set_sequence_inventory_requirements(composed, identity, invalid)



    def test_two_visible_labor_npcs_have_independent_knowledge_from_same_unconsumed_find(self):
        from adventure_studio.scumm_bootstrap import inject_actor_talk_bindings, inject_interaction_sequences
        from adventure_studio.scumm_project import SetGameVariableStep, game_variable_symbol

        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        story, native = parse_studio_project(saved)
        composed = compose_story_project(story, native)
        self.assertEqual(canonical_studio_project(story, composed), saved)
        document = parse_document(composed)
        laboratory = next(r for r in document.rooms if r.name == "Labor")
        actors = {a.talk_hotspot: a for a in document.actors if a.room == "Labor"}
        self.assertEqual(set(actors), {"Professor", "LabAssistant"})
        professor, assistant = actors["Professor"], actors["LabAssistant"]
        self.assertNotEqual(professor.id, assistant.id)
        self.assertNotEqual(professor.costume, assistant.costume)
        self.assertGreaterEqual(abs(professor.x - assistant.x), 48)
        self.assertEqual(assistant.costume, next(a.costume for a in document.actors
                                                if a.id == "SpeakerAssistant"))
        source = inject_actor_talk_bindings(scummc_room_source(laboratory), "Labor", document.actors)
        source = inject_interaction_sequences(source, laboratory.name, document.interaction_sequences,
                                              document.actors, document.costumes, laboratory)
        self.assertEqual(len(laboratory.use_rules), 2)
        from adventure_studio.scumm_assets import inventory_use_sources
        self.assertIn(("Office", "Notebook"), inventory_use_sources(document.rooms))
        self.assertIn(("Office", "Photo"), inventory_use_sources(document.rooms))
        for target, knowledge, other in (("Professor", "ProfessorBriefed", "AssistantBriefed"),
                                         ("LabAssistant", "AssistantBriefed", "ProfessorBriefed")):
            with self.subTest(target=target):
                actor = actors[target]
                self.assertIn(f"actorObject[{actor.id}] = {target};", source)
                self.assertIn(f"setObjectState({target},0);", source)
                rule = next(r for r in laboratory.use_rules if r.target_id == target)
                self.assertEqual(rule.item_id, "Office::Notebook")
                self.assertFalse(rule.consume_item or rule.hide_target or rule.open_target)
                use = next(s for s in document.interaction_sequences
                           if s.room == "Labor" and s.hotspot_id == target and s.verb == "Use")
                self.assertEqual(use.steps[0], SetGameVariableStep(knowledge, 1))
                self.assertFalse(any(isinstance(step, SetGameVariableStep) and step.name == other
                                     for step in use.steps))
                talk = next(s for s in document.interaction_sequences
                            if s.room == "Labor" and s.hotspot_id == target and s.verb == "TalkTo")
                self.assertEqual((talk.condition_variable, talk.condition_state), (knowledge, 1))
                obj = source.split(f"object {target} {{", 1)[1].split("    object ", 1)[0]
                self.assertIn(f"if({game_variable_symbol(knowledge)} == 1)", obj)
                self.assertIn(f"actorSay({actor.id},", obj)
                self.assertIn(next(h.talk_lines[0] for h in laboratory.hotspots if h.id == target), obj)
                branch = obj.split("case Use:", 1)[1]
                guard = "if(objB == Office::Notebook && getObjectOwner(Office::Notebook) == VAR_EGO) {"
                guarded = branch.split(guard, 1)[1].split("            }", 1)[0]
                self.assertIn(f"{game_variable_symbol(knowledge)} = 1;", guarded)
                self.assertNotIn(game_variable_symbol(other), branch)
                self.assertNotIn("setObjectOwner(Office::Notebook", branch)
                self.assertNotIn("setObjectState(objA,", branch)
                self.assertIn(f"actorSay({actor.id},", guarded)
        self.assertEqual(sum(h.id == "Notebook" and h.pickup
                             for r in document.rooms for h in r.hotspots), 1)


    def test_two_explicit_endings_require_both_briefings_and_export_distinct_consequences(self):
        import json
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import EndGameStep, ObjectStateStep, SetGameVariableStep, export_document
        from adventure_studio.studio_sequences import sequence_choices, append_selected_sequence_step

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            laboratory = next(r for r in document.rooms if r.name == "Labor")
            endings = [s for s in document.interaction_sequences if isinstance(s.steps[-1], EndGameStep)]
            self.assertEqual({(s.room, s.hotspot_id, s.verb) for s in endings},
                             {("Labor", "PublishResearch", "Push"), ("Labor", "ProtectResearch", "Push")})
            export_document(document, directory / "resources")
            manifest = json.loads((directory / "resources" / "game-goal.json").read_text())
            self.assertEqual(manifest["condition"], "end_game")
            self.assertNotIn("room_id", manifest)
            self.assertNotIn("fixture_probe_rgb", manifest)
            self.assertEqual({e["hotspot_id"] for e in manifest["endings"]},
                             {"PublishResearch", "ProtectResearch"})
            for ending in manifest["endings"]:
                self.assertEqual((ending["condition_variable"], ending["condition_state"],
                                  ending["condition_second_target"], ending["condition_second_value"],
                                  ending["condition_join"]), ("ProfessorBriefed", 1, "var:AssistantBriefed", 1, "and"))
            for target, color in (("PublishResearch", (35, 180, 235)), ("ProtectResearch", (210, 85, 145))):
                hotspot = next(h for h in laboratory.hotspots if h.id == target)
                self.assertFalse(hotspot.pickup)
                self.assertEqual(laboratory.palette[laboratory.pixels[hotspot.y * laboratory.geometry.room_width + hotspot.x]], color)
                self.assertNotIn(color, {laboratory.palette[p] for p in hotspot.sprite_pixels})
            for room in document.rooms:
                source = inject_interaction_sequences(scummc_room_source(room), room.name,
                              document.interaction_sequences, document.actors, document.costumes, room)
                if room.name != "Labor":
                    self.assertNotIn("shutdown();", source)
                    continue
                self.assertEqual(source.count("shutdown();"), 2)
                for target, choice, speaker, message in (
                    ("PublishResearch", 1, "SpeakerProfessor", "Die Forschung ist jetzt oeffentlich."),
                    ("ProtectResearch", 2, "SpeakerLabAssistant", "Die Forschung bleibt unter Verschluss."),
                ):
                    seq = next(s for s in endings if s.hotspot_id == target)
                    self.assertEqual((seq.condition_variable, seq.condition_state,
                                      seq.condition_second_target, seq.condition_second_value, seq.condition_join),
                                     ("ProfessorBriefed", 1, "var:AssistantBriefed", 1, "and"))
                    self.assertEqual(seq.steps[:2], (SetGameVariableStep("PublicationDecision", choice),
                                                    ObjectStateStep(target, 0)))
                    obj = source.split(f"object {target} {{", 1)[1].split("    object ", 1)[0]
                    guard = "if(!((ASGameVar_ProfessorBriefed == 1) && (ASGameVar_AssistantBriefed == 1))) return;"
                    positions = [obj.index(value) for value in (guard, f"ASGameVar_PublicationDecision = {choice};",
                                 f"setObjectState({target},0);", f'actorSay({speaker},"{message}")',
                                 "waitForMessage();", "shutdown();")]
                    self.assertEqual(positions, sorted(positions))
                    self.assertNotIn("setObjectOwner(", obj)
                    identity = next(value for _, value in sequence_choices(composed)
                                    if value.startswith(f"Labor|{target}|Push|"))
                    with self.assertRaises(ValueError):
                        append_selected_sequence_step(composed, identity, "Warten", None, None, None, 1)


if __name__ == "__main__":
    unittest.main()

import tempfile
import json
import unittest
from dataclasses import replace
from pathlib import Path

from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.image_pipeline import FixtureImageProvider, IndexedImage
from adventure_studio.story import Chapter, Item, Puzzle, Scene, Story
from adventure_studio.story_to_scumm import compile_story_to_scumm


def small_story() -> Story:
    return Story(
        chapters=(Chapter("intro", "Insel", "Ein Ausweg muss gefunden werden."),),
        scenes=(Scene("Tavern", "intro", "Taverne", "Ein kaputter Kuehlschrank"),
                Scene("Shed", "intro", "Schuppen", "Ein sicherer Unterschlupf")),
        characters=(),
        items=(Item("Key", "Schlüssel", "Ein rostiger Schlüssel", "Tavern"),
               Item("Pineapple", "Ananas", "Verschimmelte Ananas", "Tavern", "decoration")),
        puzzles=(Puzzle("Unlock", "Öffne den Schuppen", "Tavern", ("Key",), "Shed"),),
        starting_scene_id="Tavern", final_puzzle_id="Unlock",
    )


class StoryToScummTests(unittest.TestCase):
    def test_native_room_capacity_replaces_artificial_sixty_four_room_quota(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.scumm_project import MAX_PROJECT_ROOMS
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from room_limit_story import room_limit_story

        # ScummVM v6 direct IDs 1..127, one additional ScummC ResRoom.
        self.assertEqual(MAX_PROJECT_ROOMS, 126)
        for count in (65, 126):
            with self.subTest(count=count):
                story = room_limit_story(count)
                self.assertTrue(assess_export(story).exportable)
                game = compile_story_to_scumm(story)
                self.assertEqual(len(game.rooms), count)
                self.assertEqual(game.rooms[0].name, "Room001")
                self.assertEqual(game.rooms[-1].name, f"Room{count:03d}")
                self.assertEqual(parse_document(canonical_json(game)), game)
                if count == 126:
                    saved = canonical_studio_project(canonical_story_json(story))
                    _, reopened = parse_studio_project(saved)
                    self.assertEqual(parse_document(reopened), game)
        too_many = room_limit_story(127)
        assessment = assess_export(too_many)
        self.assertFalse(assessment.exportable)
        self.assertEqual(assessment.blockers[0].code, "ROOM_GRAPH_EXPORT_UNSUPPORTED")
        self.assertIn("126", assessment.blockers[0].reason)
        with self.assertRaisesRegex(ValueError, "126"):
            compile_story_to_scumm(too_many)
        document = json.loads(canonical_json(compile_story_to_scumm(room_limit_story(65))))
        # Reject the count before processing invalid or duplicated room entries.
        document["rooms"] = [document["rooms"][0]] * 127
        with self.assertRaisesRegex(ValueError, "126"):
            parse_document(json.dumps(document))

    def test_local_final_puzzle_supports_one_room_and_native_end_game(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import EndGameStep
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

        base = small_story()
        for required in ((), ("Key",), ("Key", "Badge")):
            with self.subTest(required=required):
                items = tuple(Item(i, i, i, "Tavern") for i in required)
                story = replace(base, scenes=base.scenes[:1], items=items,
                                puzzles=(Puzzle("Finish", "Rescue completed", "Tavern", required),),
                                final_puzzle_id="Finish")
                self.assertTrue(assess_export(story).exportable)
                game = compile_story_to_scumm(story)
                self.assertEqual(len(game.rooms), 1)
                room, = game.rooms
                self.assertIsNone(room.goal_text)
                ending, = game.interaction_sequences
                self.assertEqual((ending.room, ending.hotspot_id, ending.verb),
                                 ("Tavern", "DoorLocalFinish", "Use" if required else "Open"))
                self.assertIsInstance(ending.steps[-1], EndGameStep)
                self.assertTrue(ending.story_generated)
                self.assertEqual(parse_document(canonical_json(game)), game)
                raw = canonical_story_json(story)
                saved = canonical_studio_project(raw)
                self.assertNotIn("interaction_sequences", json.loads(saved)["native"])
                story_raw, native = parse_studio_project(saved)
                self.assertEqual(story_raw, raw)
                self.assertEqual(parse_document(native), game)
                self.assertEqual(canonical_studio_project(story_raw, native), saved)
                # Replacing the Story's final puzzle regenerates rather than
                # retaining a stale native end action or a second source of truth.
                changed = replace(story, puzzles=(replace(story.puzzles[0], id="Rescue"),),
                                  final_puzzle_id="Rescue")
                changed_raw = canonical_story_json(changed)
                _, changed_native = parse_studio_project(canonical_studio_project(changed_raw, native))
                self.assertEqual(parse_document(changed_native).interaction_sequences[0].hotspot_id,
                                 "DoorLocalRescue")
                with tempfile.TemporaryDirectory() as tmp:
                    directory = Path(tmp)
                    export_document(game, directory)
                    source = (directory / "Tavern.scc").read_text()
                    rendered = inject_interaction_sequences(source, room.name,
                                      game.interaction_sequences, (), (), room)
                    final_case = rendered.split("object DoorLocalFinish {", 1)[1]
                    self.assertIn("shutdown();", final_case)
                    if required:
                        guard = "if(objB == " + required[0]
                        self.assertLess(final_case.index(guard), final_case.index("shutdown();"))
                        for item in required:
                            self.assertIn(f"getObjectOwner({item}) == VAR_EGO", final_case)
                        self.assertLess(final_case.index("waitForMessage();"), final_case.index("shutdown();"))
                    else:
                        self.assertIn("case Open:", final_case)
                    goal = json.loads((directory / "game-goal.json").read_text())
                    self.assertEqual(goal["condition"], "end_game")
                    self.assertEqual(goal["hotspot_id"], "DoorLocalFinish")

    def test_local_final_in_second_room_preserves_return_and_authored_sequences(self):
        from adventure_studio.scumm_project import DelayStep, InteractionSequence
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import sequence_choices

        base = small_story()
        story = replace(base, items=(*base.items, Item("Badge", "Badge", "Needed later", "Tavern")),
                        puzzles=(*base.puzzles, Puzzle("Finish", "Rescue completed", "Shed", ("Badge",))),
                        final_puzzle_id="Finish")
        game = compile_story_to_scumm(story)
        rooms = {r.name: r for r in game.rooms}
        self.assertTrue(any(h.exit_destination == "Tavern" for h in rooms["Shed"].hotspots))
        self.assertEqual(rooms["Shed"].use_rules[0].item_id, "Tavern::Badge")
        self.assertTrue(all(r.goal_text is None for r in game.rooms))
        authored = InteractionSequence("Tavern", "Pineapple", "Push", (DelayStep(1),))
        native = canonical_json(replace(game, interaction_sequences=(*game.interaction_sequences, authored)))
        raw = canonical_story_json(story)
        saved = canonical_studio_project(raw, native)
        self.assertEqual(len(json.loads(saved)["native"]["interaction_sequences"]), 1)
        _, reopened = parse_studio_project(saved)
        self.assertEqual(parse_document(reopened).interaction_sequences, (*game.interaction_sequences, authored))
        self.assertEqual(len(sequence_choices(reopened)), 1)

    def test_default_provider_preserves_fixture_pixels_and_palette(self):
        game = compile_story_to_scumm(small_story())
        self.assertEqual(game.rooms[0].pixels[:2], bytes((0, 0)))
        self.assertEqual(game.rooms[0].pixels[320], 2)
        self.assertEqual(game.rooms[1].pixels[:2], bytes((6, 6)))
        self.assertEqual(game.rooms[0].palette[0], (70, 130, 190))

    def test_custom_provider_can_supply_room_images_without_new_build_path(self):
        current = compile_story_to_scumm(small_story())
        provider = FixtureImageProvider({
            f"scene-{room.name.lower()}-{'goal' if room.goal_text else 'main'}":
                IndexedImage(room.pixels, room.palette, room.geometry.room_width,
                             room.geometry.room_height, "cache:fixture-v1")
            for room in current.rooms
        })
        self.assertEqual(canonical_json(current),
                         canonical_json(compile_story_to_scumm(small_story(), provider)))

    def test_invalid_external_provider_dimensions_fail_before_scumm_export(self):
        sample = IndexedImage(b"\x00", ((0, 0, 0),), 1, 1, "cache:test")
        provider = FixtureImageProvider({"scene-tavern-main": sample})
        with self.assertRaisesRegex(ValueError, "dimensions disagree"):
            compile_story_to_scumm(small_story(), provider)

    def test_story_generates_complete_room_resources_and_goal(self):
        game = compile_story_to_scumm(small_story())
        self.assertEqual(tuple(r.name for r in game.rooms), ("Tavern", "Shed"))
        self.assertEqual(game.rooms[0].use_rules[0].item_id, "Key")
        self.assertEqual(game.rooms[0].use_rules[0].target_id, "Door")
        self.assertEqual(game.rooms[0].hotspots[0].id, "Pineapple")
        self.assertEqual(game.rooms[1].goal_text, "Offne den Schuppen")
        with tempfile.TemporaryDirectory() as tmp:
            game = parse_document(canonical_json(game))
            export_document(game, Path(tmp))
            self.assertIn("object Pineapple", (Path(tmp) / "Tavern.scc").read_text())
            self.assertIn("startRoom(Shed)", (Path(tmp) / "Tavern.scc").read_text())
            self.assertTrue((Path(tmp) / "game-goal.json").exists())

    def test_second_story_generates_different_resources(self):
        first = small_story()
        second = replace(first, chapters=(Chapter("seaside", "Hafen", "Neue Geschichte"),),
                         scenes=(replace(first.scenes[0], chapter_id="seaside", title="Altes Haus"),
                                 replace(first.scenes[1], chapter_id="seaside", title="Leuchtturm")),
                         items=(replace(first.items[0], name="Messingschlüssel"), first.items[1]))
        self.assertNotEqual(canonical_json(compile_story_to_scumm(first)),
                            canonical_json(compile_story_to_scumm(second)))

    def test_two_required_inventory_items_produce_guarded_use_rule(self):
        story = small_story()
        story = replace(story,
                        items=story.items + (Item("Badge", "Abzeichen", "Wichtig", "Tavern"),),
                        puzzles=(replace(story.puzzles[0], requires=("Key", "Badge")),))
        game = compile_story_to_scumm(story)
        self.assertEqual(game.rooms[0].use_rules[0].requires_inventory, ("Badge",))
        with tempfile.TemporaryDirectory() as tmp:
            export_document(game, Path(tmp))
            room_source = (Path(tmp) / "Tavern.scc").read_text(encoding="utf-8")
            self.assertIn("if(objB == Key && getObjectOwner(Key) == VAR_EGO && getObjectOwner(Badge) == VAR_EGO)", room_source)
            self.assertEqual((Path(tmp) / "inventory-ids.txt").read_text().strip(), "Badge,Key")
            self.assertTrue((Path(tmp) / "Inv_Badge.bmp").is_file())
            goal = json.loads((Path(tmp) / "game-goal.json").read_text())
            self.assertEqual(goal["fixture_inventory_gates"],
                             [{"item_id": "Badge", "rgb": [225, 80, 180]}])
            self.assertNotEqual(game.rooms[0].hotspots[1].sprite_pixels,
                                game.rooms[0].hotspots[2].sprite_pixels)

    def test_unsupported_story_mechanics_fail_closed(self):
        story = small_story()
        from adventure_studio.story import Character
        game = compile_story_to_scumm(replace(
            story, characters=(Character("hero", "Held", "Steht im Raum", "Tavern"),)))
        self.assertEqual(next(h.id for h in game.rooms[0].hotspots if h.id == "hero"), "hero")
        with self.assertRaisesRegex(ValueError, "Story text"):
            compile_story_to_scumm(replace(
                story, characters=(Character("hero", "Held", "", "Tavern"),)))
        with self.assertRaisesRegex(ValueError, "Unreferenced pickup"):
            compile_story_to_scumm(replace(story, items=story.items +
                                           (Item("Coin", "Münze", "Gold", "Tavern"),)))

    def test_r09_story_owns_two_independent_local_gate_targets(self):
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_sequences import (
            author_room_box_connections, author_room_walkbox,
            author_room_walkbox_gate, compose_story_project,
        )
        from adventure_studio.scumm_assets import scummc_room_source

        story = small_story()
        story = replace(
            story,
            items=story.items + (
                Item("LatchKey", "Riegelschluessel", "Oeffnet die Nebentuer", "Tavern"),
                Item("CellarKey", "Kellerschluessel", "Oeffnet die Kellertuer", "Tavern"),
            ),
            puzzles=story.puzzles + (
                Puzzle("Side", "Nebentuer oeffnen", "Tavern", ("LatchKey",), None),
                Puzzle("Cellar", "Kellertuer oeffnen", "Tavern", ("CellarKey",), None),
            ),
        )
        story_raw = canonical_story_json(story)
        original = compile_story_to_scumm(story)
        self.assertEqual(
            [(rule.item_id, rule.target_id) for rule in original.rooms[0].use_rules],
            [("Key", "Door"), ("LatchKey", "DoorLocalSide"),
             ("CellarKey", "DoorLocalCellar")],
        )
        raw = canonical_json(original)
        for box, corners in (
            (1, "0,70; 110,70; 110,150; 0,150"),
            (2, "110,70; 240,70; 240,108; 110,108"),
            (3, "110,112; 240,112; 240,150; 110,150"),
            (4, "240,70; 639,70; 639,150; 240,150"),
        ):
            raw = author_room_walkbox(raw, "Tavern", box, corners)
        raw = author_room_box_connections(raw, "Tavern",
                                          "1-2; 2-4; 1-3; 3-4")
        raw = author_room_walkbox_gate(raw, "Tavern", "DoorLocalSide", 2, reversible=True)
        raw = author_room_walkbox_gate(raw, "Tavern", "DoorLocalCellar", 3, reversible=True)
        composed = parse_document(compose_story_project(story_raw, raw))
        room = composed.rooms[0]
        self.assertEqual(
            [(rule.target_id, rule.unlock_walkbox, rule.reversible_walkbox)
             for rule in room.use_rules],
            [("Door", None, False), ("DoorLocalSide", 2, True),
             ("DoorLocalCellar", 3, True)],
        )
        self.assertEqual(parse_document(canonical_json(composed)), composed)
        source = scummc_room_source(room)
        self.assertIn("getObjectState(DoorLocalSide)", source)
        self.assertIn("getObjectState(DoorLocalCellar)", source)
        self.assertIn("if(objB == LatchKey", source)
        self.assertIn("if(objB == CellarKey", source)
        self.assertIn("setBoxFlags([2],128);", source)
        self.assertIn("setBoxFlags([3],128);", source)
        with tempfile.TemporaryDirectory() as directory:
            export_document(composed, Path(directory))
            self.assertTrue((Path(directory) / "Tavern.scc").is_file())

    def test_free_two_room_passage_requires_no_inventory_and_has_return(self):
        from adventure_studio.scumm_assets import scummc_room_source

        story = small_story()
        story = replace(story, items=tuple(i for i in story.items if i.role == "decoration"),
                        puzzles=(replace(story.puzzles[0], requires=()),))
        document = parse_document(canonical_json(compile_story_to_scumm(story)))
        tavern, shed = document.rooms
        for room, target, destination in ((tavern, "Door", "Shed"),
                                          (shed, "Back2", "Tavern")):
            hotspot = next(h for h in room.hotspots if h.id == target)
            self.assertEqual(hotspot.exit_destination, destination)
            self.assertIsNone(hotspot.open_sprite_pixels)
            self.assertEqual(room.use_rules, ())
            self.assertFalse(any(h.pickup for h in room.hotspots))
            source = scummc_room_source(room)
            self.assertIn(f"startRoom({destination});", source)
            self.assertNotIn("getObjectState(objA)", source)

    def test_branched_hub_collects_both_remote_keys_before_final_exit(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.story import verify_story
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_service import scene_preview

        from adventure_studio.story_document import parse_story_document
        example = Path(__file__).resolve().parents[1] / "examples/room_graph_hub_story.json"
        story = parse_story_document(example.read_text(encoding="utf-8"))
        self.assertIn("solve:Finish", verify_story(story))
        self.assertTrue(assess_export(story).exportable)
        raw = canonical_story_json(story)
        story_raw, native_raw = parse_studio_project(canonical_studio_project(raw))
        self.assertEqual(story_raw, raw)
        document = parse_document(native_raw)
        self.assertEqual(document, compile_story_to_scumm(story))
        self.assertEqual(document, compile_story_to_scumm(
            replace(story, scenes=tuple(reversed(story.scenes)),
                    puzzles=tuple(reversed(story.puzzles)))))
        rooms = {room.name: room for room in document.rooms}
        self.assertEqual(document.rooms[0].name, "Hub")
        self.assertEqual({r.name for r in document.rooms if r.goal_text}, {"Goal"})
        exits = {h.id: h for h in rooms["Hub"].hotspots if h.exit_destination}
        self.assertEqual({id_: h.exit_destination for id_, h in exits.items()},
                         {"Door": "Goal", "DoorRouteLeft": "LeftRoom",
                          "DoorRouteRight": "RightRoom"})
        self.assertEqual(len({(h.x, h.y) for h in exits.values()}), len(exits))
        self.assertEqual(exits["Door"].x, 280)
        self.assertTrue(all(h.y == 100 and h.x + h.width <= 320
                            for h in exits.values()))
        self.assertTrue(all(a.x + a.width <= b.x or b.x + b.width <= a.x
                            for i, a in enumerate(exits.values())
                            for b in tuple(exits.values())[i+1:]))

        for name, id_ in (("LeftRoom", "BackRouteLeft"), ("RightRoom", "BackRouteRight")):
            back, = [h for h in rooms[name].hotspots if h.exit_destination]
            self.assertEqual((back.id, back.exit_destination), (id_, "Hub"))
            self.assertIsNone(back.open_sprite_pixels)
        final_rule, = rooms["Hub"].use_rules
        self.assertEqual((final_rule.item_id, final_rule.target_id, final_rule.requires_inventory),
                         ("LeftRoom::LeftKey", "Door", ("RightRoom::RightKey",)))
        markers = scene_preview(raw, "Hub")[4]
        self.assertEqual({(label, x, y, w, h) for label, x, y, w, h in markers
                          if label in {item.label for item in exits.values()}},
                         {(h.label, h.x, h.y, h.width, h.height) for h in exits.values()})
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            export_document(document, directory)
            source = (directory / "Hub.scc").read_text()
            for room in ("Goal", "LeftRoom", "RightRoom"):
                self.assertIn(f"startRoom({room});", source)
            self.assertIn("getObjectOwner(LeftRoom::LeftKey) == VAR_EGO", source)
            self.assertIn("getObjectOwner(RightRoom::RightKey) == VAR_EGO", source)
            self.assertIn("getObjectState(objA) == 2", source)
            for name in ("LeftRoom", "RightRoom"):
                self.assertIn("startRoom(Hub);", (directory / f"{name}.scc").read_text())

    def test_branched_exit_layout_does_not_cover_existing_room_objects(self):
        from adventure_studio.story import Placement
        from adventure_studio.story_document import canonical_story_json, parse_story_document
        from adventure_studio.studio_service import scene_preview

        example = Path(__file__).resolve().parents[1] / "examples/room_graph_hub_story.json"
        story = parse_story_document(example.read_text(encoding="utf-8"))
        story = replace(story, items=(*story.items,
            Item("Notice", "Notice", "An important note", "Hub", "decoration"),
            Item("Spare", "Spare", "An optional key", "Hub", keep_unreferenced=True)),
            placements=(*story.placements, Placement("Notice", 256, 100),
                        Placement("Spare", 280, 100)))
        hub = compile_story_to_scumm(story).rooms[0]
        exits = [h for h in hub.hotspots if h.exit_destination]
        for exit in exits:
            for other in hub.hotspots:
                if other.id != exit.id:
                    self.assertTrue(exit.x + exit.width <= other.x or other.x + other.width <= exit.x
                                    or exit.y + exit.height <= other.y or other.y + other.height <= exit.y,
                                    (exit.id, other.id))
        markers = scene_preview(canonical_story_json(story), "Hub")[4]
        self.assertEqual({(h.label, h.x, h.y, h.width, h.height) for h in exits},
                         {m for m in markers if m[0] in {h.label for h in exits}})

    def test_cyclic_room_graph_guards_reverse_passages_by_actual_traversal(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.story_document import canonical_story_json, parse_story_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_service import scene_preview

        example = Path(__file__).resolve().parents[1] / "examples/room_graph_cycle_story.json"
        story = parse_story_document(example.read_text(encoding="utf-8"))
        self.assertTrue(assess_export(story).exportable)
        document = compile_story_to_scumm(story)
        from adventure_studio.scumm_assets import passage_symbol
        raw = canonical_story_json(story)
        saved, native = parse_studio_project(canonical_studio_project(raw))
        self.assertEqual(saved, raw)
        self.assertEqual(parse_document(native), document)
        self.assertEqual(document, compile_story_to_scumm(
            replace(story, scenes=tuple(reversed(story.scenes)),
                    puzzles=tuple(reversed(story.puzzles)))))
        rooms = {room.name: room for room in document.rooms}
        self.assertEqual(document.rooms[0].name, "Hub")
        self.assertEqual({r.name for r in document.rooms if r.goal_text}, {"Goal"})
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            export_document(document, directory)
            for puzzle in story.puzzles:
                forward = next(h for h in rooms[puzzle.scene_id].hotspots
                               if h.id == "DoorRoute" + puzzle.id)
                reverse = next(h for h in rooms[puzzle.opens_scene_id].hotspots
                               if h.id == "BackRoute" + puzzle.id)
                ref = puzzle.scene_id + "::" + forward.id
                self.assertEqual(reverse.return_of, ref)
                self.assertEqual(reverse.exit_destination, puzzle.scene_id)
                symbol = passage_symbol(ref)
                source = (directory / (puzzle.scene_id + ".scc")).read_text()
                forward_code = source.split("object " + forward.id + " {", 1)[1].split(
                    "    object ", 1)[0]
                self.assertIn(symbol + " = 1;", forward_code)
                self.assertLess(forward_code.index(symbol + " = 1;"),
                                forward_code.index("startRoom(" + puzzle.opens_scene_id + ");"))
                if puzzle.requires:
                    self.assertLess(forward_code.index("if(getObjectState(objA) == 2)"),
                                    forward_code.index(symbol + " = 1;"))
                back_source = (directory / (puzzle.opens_scene_id + ".scc")).read_text()
                reverse_code = back_source.split("object " + reverse.id + " {", 1)[1].split(
                    "    object ", 1)[0]
                self.assertIn("if(!" + symbol + ") return;", reverse_code)
                self.assertLess(reverse_code.index("if(!" + symbol + ") return;"),
                                reverse_code.index("startRoom(" + puzzle.scene_id + ");"))
        for room in document.rooms:
            exits = [h for h in room.hotspots if h.exit_destination]
            for a in exits:
                for b in room.hotspots:
                    if a.id != b.id:
                        self.assertTrue(a.x+a.width <= b.x or b.x+b.width <= a.x
                                        or a.y+a.height <= b.y or b.y+b.height <= a.y,
                                        (room.name, a.id, b.id))
            markers = scene_preview(raw, room.name)[4]
            self.assertTrue(all((h.label, h.x, h.y, h.width, h.height) in markers
                                for h in exits))

    def test_final_passage_ends_only_after_successful_traversal(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.scumm_assets import passage_symbol
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import EndGameStep
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

        base = small_story()
        alternative = Puzzle("Alternative", "Visit shed", "Tavern", (), "Shed")
        for destination in ("Shed", "Tavern"):
            for required in ((), ("Key",), ("Key", "Badge")):
                with self.subTest(destination=destination, required=required):
                    origin = "Tavern" if destination == "Shed" else "Shed"
                    final = Puzzle("Finish", "Finish adventure", origin, required, destination)
                    items = (base.items[1], *(Item(i, i, i, "Tavern") for i in required))
                    story = replace(base, items=items, puzzles=(alternative, final),
                                    final_puzzle_id=final.id)
                    self.assertTrue(assess_export(story).exportable)
                    game = compile_story_to_scumm(story)
                    self.assertEqual(len(game.rooms), 2)
                    self.assertEqual(game.rooms[0].name, story.starting_scene_id)
                    self.assertTrue(all(room.goal_text is None for room in game.rooms))
                    ending, = game.interaction_sequences
                    self.assertEqual((ending.room, ending.hotspot_id, ending.verb),
                                     (origin, "DoorRouteFinish", "WalkTo"))
                    self.assertEqual(ending.steps, (EndGameStep(),))
                    self.assertTrue(ending.story_generated)
                    saved = canonical_studio_project(canonical_story_json(story))
                    self.assertNotIn("interaction_sequences", json.loads(saved)["native"])
                    _, reopened = parse_studio_project(saved)
                    self.assertEqual(parse_document(reopened), game)
                    with tempfile.TemporaryDirectory() as tmp:
                        directory = Path(tmp)
                        export_document(game, directory)
                        manifest = json.loads((directory / "game-goal.json").read_text())
                        self.assertEqual((manifest["condition"], manifest["room_id"],
                                          manifest["hotspot_id"], manifest["verb"]),
                                         ("end_game", origin, "DoorRouteFinish", "WalkTo"))
                        rendered = {room.name: inject_interaction_sequences(
                            (directory / f"{room.name}.scc").read_text(), room.name,
                            game.interaction_sequences, (), (), room) for room in game.rooms}
                        symbol = passage_symbol(f"{origin}::DoorRouteFinish")
                        source = rendered[origin].split("object DoorRouteFinish {", 1)[1]
                        walk = source.split("case WalkTo:", 1)[1].split("return;", 1)[0]
                        self.assertLess(walk.index(f"{symbol} = 1;"), walk.index(f"startRoom({destination});"))
                        if required:
                            self.assertLess(walk.index("if(getObjectState(objA) == 2)"), walk.index(f"{symbol} = 1;"))
                        self.assertNotIn("shutdown();", rendered[origin])
                        entry = rendered[destination].split("local script entry() {", 1)[1]
                        self.assertIn(f"if({symbol}) shutdown();", entry)
                        self.assertEqual(rendered[destination].count("shutdown();"), 1)

    def test_final_passage_preserves_authored_walk_guard_and_preview(self):
        from adventure_studio.scumm_assets import passage_symbol
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.story_document import canonical_story_json
        from adventure_studio.studio_preview import authoring_scene_preview
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_choices

        base = small_story()
        story = replace(base, items=(base.items[1],),
                        puzzles=(Puzzle("Visit", "Visit", "Tavern", (), "Shed"),
                                 Puzzle("Finish", "Finish", "Tavern", (), "Shed")),
                        final_puzzle_id="Finish")
        raw = canonical_story_json(story)
        game = compile_story_to_scumm(story)
        for room in game.rooms:
            width, height, pixels, palette, _ = authoring_scene_preview(story, room.name)
            self.assertEqual((width, height, pixels, palette),
                             (room.geometry.room_width, room.geometry.room_height, room.pixels, room.palette))
        guarded = append_sequence_step(canonical_json(game), "Tavern", "DoorRouteFinish",
                                       "WalkTo", "Warten", None, None, None, 1,
                                       condition_target="var:Ready", condition_state=1)
        saved = canonical_studio_project(raw, guarded)
        _, reopened = parse_studio_project(saved)
        document = parse_document(reopened)
        self.assertEqual(len(document.interaction_sequences), 2)
        self.assertEqual(len(sequence_choices(reopened)), 1)
        self.assertTrue(document.interaction_sequences[0].story_generated)
        self.assertEqual(document.interaction_sequences[1].condition_variable, "Ready")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            export_document(document, directory)
            rendered = inject_interaction_sequences((directory / "Tavern.scc").read_text(),
                         "Tavern", document.interaction_sequences, (), (), document.rooms[0])
            walk = rendered.split("object DoorRouteFinish {", 1)[1].split("case WalkTo:", 1)[1]
            from adventure_studio.scumm_project import game_variable_symbol
            guard = game_variable_symbol("Ready")
            flag = passage_symbol("Tavern::DoorRouteFinish")
            self.assertLess(walk.index(guard), walk.index(f"{flag} = 1;"))
            self.assertLess(walk.index(f"{flag} = 1;"), walk.index("startRoom(Shed);"))

    def test_unreachable_room_fails_closed_but_same_pickup_can_open_two_rooms(self):
        story = small_story()
        with self.assertRaisesRegex(ValueError, "All rooms must be reachable"):
            compile_story_to_scumm(replace(story, scenes=story.scenes + (
                Scene("Final", "intro", "Final", "Final room"),)))
        other = Puzzle("Other", "Another lock", "Shed", ("Key",), "Final")
        game = compile_story_to_scumm(replace(story, puzzles=story.puzzles + (other,),
                                               scenes=story.scenes + (Scene("Final", "intro", "Final", "Final room"),),
                                               final_puzzle_id="Other"))
        self.assertEqual(game.rooms[1].use_rules[0].item_id, "Tavern::Key")
        self.assertEqual([h.id for room in game.rooms for h in room.hotspots if h.pickup], ["Key"])


if __name__ == "__main__":
    unittest.main()

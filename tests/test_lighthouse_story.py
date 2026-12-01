"""LH01: author a conversation reward, not a loose key on the ground."""
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.build_lighthouse import author_project

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_actor_talk_bindings
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.story import Item, Placement, compile_story, validate_story, verify_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_service import add_inventory_recipe, add_room_item, change_item_giver, change_position
from adventure_studio.studio_sequences import author_use_consumption, compose_story_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "lighthouse_story.json"


def two_room_story():
    story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
    return replace(story, scenes=story.scenes[:2], puzzles=story.puzzles[:2],
                   final_puzzle_id="OpenWorkshop",
                   items=(*story.items[:1], Item("WorkshopExit", "Ausgang zum Hafen",
                           "Zurueck zur Hafenmeisterin.", "Workshop", "decoration"),
                          *(i for i in story.items[1:] if i.scene_id in ("Harbor", "Workshop"))),
                   placements=(Placement("WorkshopExit", 120, 100),
                               *(p for p in story.placements if p.item_id not in ("LightSwitch", "LampCover"))))


def story_before_repair():
    story = two_room_story()
    repair_items = {i for recipe in story.recipes
                    for i in (*recipe.ingredients, recipe.result_item_id)}
    return replace(story, recipes=(), items=tuple(i for i in story.items if i.id not in repair_items),
                   puzzles=tuple(p for p in story.puzzles if not repair_items.intersection(p.requires)),
                   placements=tuple(p for p in story.placements if p.item_id not in repair_items))


class LighthouseStoryTests(unittest.TestCase):
    def test_conversation_grants_hidden_key_once_and_preserves_door_rule(self):
        story = two_room_story()
        ordinary = canonical_story_json(replace(
            story, items=(replace(story.items[0], given_by=None), *story.items[1:])))
        authored = change_item_giver(ordinary, "WorkshopKey", "HarborMaster").story_json
        self.assertIn("talk:HarborMaster", verify_story(parse_story_document(authored)))
        native = compose_story_project(authored)
        saved = canonical_studio_project(authored, native)
        restored_story, restored = parse_studio_project(saved)
        self.assertEqual(compose_story_project(restored_story, restored), native)
        room = parse_document(restored).rooms[0]
        self.assertEqual(room.use_rules[0].item_id, "WorkshopKey")
        self.assertFalse(room.use_rules[0].consume_item)
        source = scummc_room_source(room)
        npc = source.split("object HarborMaster {", 1)[1].split("object WorkshopKey {", 1)[0]
        key = source.split("object WorkshopKey {", 1)[1].split("object HarborNote {", 1)[0]
        self.assertIn("case TalkTo:", npc)
        self.assertIn("if(getObjectOwner(WorkshopKey) == 0xF && getObjectState(WorkshopKey) == 0)", npc)
        self.assertIn("pickupObject(WorkshopKey,VAR_ROOM);", npc)
        self.assertIn("setObjectState(WorkshopKey,0);", npc)
        self.assertNotIn("setObjectState(WorkshopKey,1);", npc)
        self.assertIn("state = 0;", key)
        self.assertNotIn("case PickUp:", key)
        reset = change_item_giver(authored, "WorkshopKey", None).story_json
        self.assertNotIn("given_by", reset)
        self.assertIn("take:WorkshopKey", verify_story(parse_story_document(reset)))

    def test_conversation_grants_all_items_in_one_action(self):
        story = story_before_repair()
        second = replace(story.items[0], id="Permit", name="Permit")
        story = replace(story, items=(*story.items, second),
                        puzzles=(replace(story.puzzles[0], requires=("WorkshopKey", "Permit")),))
        actions = compile_story(story).actions
        talk = next(action for action in actions if action.id == "talk:HarborMaster")
        self.assertEqual(len(talk.effects), 4)
        self.assertEqual([action.id for action in actions if action.id.startswith("take:")], ["take:HarborNote"])
        room = parse_document(compose_story_project(canonical_story_json(story))).rooms[0]
        self.assertEqual(next(h for h in room.hotspots if h.id == "HarborMaster").talk_rewards,
                         ("WorkshopKey", "Permit"))

    def test_optional_inventory_item_survives_authoring_and_is_not_required(self):
        story = two_room_story()
        ordinary = canonical_story_json(replace(
            story, items=tuple(i for i in story.items if i.id != "HarborNote"),
            placements=tuple(p for p in story.placements if p.item_id != "HarborNote")))
        authored = add_room_item(ordinary, "Harbor", "HarborNote",
                                 "Notiz", "Wetterbericht", "pickup")
        self.assertFalse(authored.report.export_warning)
        self.assertFalse(authored.report.consolidated)
        positioned = change_position(authored.story_json, "HarborNote", 125, 100).story_json
        with TemporaryDirectory() as temporary:
            saved = author_project(positioned, Path(temporary))
            restored_story, native = parse_studio_project(saved)
            parsed = parse_story_document(restored_story)
            note = next(i for i in parsed.items if i.id == "HarborNote")
            self.assertTrue(note.keep_unreferenced)
            self.assertIn("take:HarborNote", [a.id for a in compile_story(parsed).actions])
            self.assertNotIn("take:HarborNote", verify_story(parsed))
            harbor = parse_document(native).rooms[0]
            hotspot = next(h for h in harbor.hotspots if h.id == note.id)
            self.assertTrue(hotspot.pickup)
            self.assertEqual((hotspot.x, hotspot.y), (125, 100))
            self.assertEqual([r.item_id for r in harbor.use_rules], ["WorkshopKey"])
            self.assertEqual(harbor.use_rules[0].requires_inventory, ())
            self.assertFalse(harbor.use_rules[0].consume_item)

    def test_optional_pickups_can_be_authored_in_the_last_room(self):
        from adventure_studio.studio_preview import preview_positions
        from adventure_studio.story import Item

        story = story_before_repair()
        base = replace(story, items=tuple(i for i in story.items if i.id != "HarborNote"),
                       placements=tuple(p for p in story.placements if p.item_id != "HarborNote"))
        # The nine-object palette extension removed the old three-object
        # global limit. Five optional pickups fit the final room's default
        # layout; nine plus the required key exceed the route's limit.
        for count in (0, 1, 2, 4, 5, 9):
            with self.subTest(count=count):
                extra = tuple(Item(f"Note{i}", f"Note {i}", "Weather", "Workshop",
                                   keep_unreferenced=True) for i in range(count))
                candidate = replace(base, items=base.items + extra)
                raw = canonical_story_json(candidate)
                parsed = parse_story_document(raw)
                self.assertEqual(candidate, parsed)
                self.assertTrue(all(i.id in preview_positions(parsed, "Workshop") for i in extra))
                if count == 9:
                    with self.assertRaisesRegex(ValueError, "at most 9 inventory objects across the route"):
                        compose_story_project(raw)
                else:
                    room = parse_document(compose_story_project(raw)).rooms[-1]
                    self.assertEqual([(h.id, h.x) for h in room.hotspots if h.pickup],
                                     [(i.id, 200 + n * 26) for n, i in enumerate(extra)])

    def test_authored_workshop_round_trip_uses_existing_exit_and_png_contracts(self):
        with TemporaryDirectory() as temporary:
            saved = author_project(canonical_story_json(two_room_story()), Path(temporary))
            story_raw, native = parse_studio_project(saved)
            composed = compose_story_project(story_raw, native)
            self.assertEqual(canonical_studio_project(story_raw, composed), saved)
            document = parse_document(composed)
            harbor, workshop = document.rooms
            self.assertTrue(harbor.authored_background)
            self.assertTrue(workshop.authored_background)
            self.assertGreater(len(set(harbor.pixels)), 4)
            self.assertGreater(len(set(workshop.pixels)), 4)
            door = next(h for h in harbor.hotspots if h.id == "Door")
            back = next(h for h in workshop.hotspots if h.id == "WorkshopExit")
            self.assertEqual((door.x, door.y, door.exit_destination), (240, 100, "Workshop"))
            self.assertEqual(door.arrival_position, (60, 100))
            self.assertEqual((back.x, back.y, back.exit_destination), (120, 100, "Harbor"))
            self.assertTrue(back.authored_exit_connection)
            self.assertEqual(back.arrival_position, (160, 100))
            self.assertEqual(harbor.use_rules[0].item_id, "WorkshopKey")
            self.assertFalse(harbor.use_rules[0].consume_item)
            self.assertIn("startRoom(Harbor);", scummc_room_source(workshop))
            actor = next(a for a in document.actors if a.id == "SpeakerHarborMaster")
            self.assertEqual((actor.costume, actor.room, actor.x, actor.y, actor.talk_hotspot),
                             ("HarborMasterCoat", "Harbor", 160, 130, "HarborMaster"))
            costume = next(c for c in document.costumes if c.name == actor.costume)
            self.assertEqual((costume.frames[0].width, costume.frames[0].height), (32, 48))
            self.assertIn((195, 40, 45), costume.palette)
            npc = next(h for h in harbor.hotspots if h.id == actor.talk_hotspot)
            self.assertEqual(npc.talk_actor_lines, (actor.id,))
            self.assertEqual(npc.talk_rewards, ("WorkshopKey",))
            source = inject_actor_talk_bindings(scummc_room_source(harbor), harbor.name, document.actors)
            self.assertIn("actorObject[SpeakerHarborMaster] = HarborMaster;", source)
            self.assertIn("setObjectState(HarborMaster,0);", source)
            self.assertIn("setObjectClass(HarborMaster,[160]);", source)
            self.assertIn("actorSay(SpeakerHarborMaster,", source)
            self.assertIn("pickupObject(WorkshopKey,VAR_ROOM);", source)
            other = inject_actor_talk_bindings(scummc_room_source(workshop), workshop.name, document.actors)
            self.assertIn("actorObject[SpeakerHarborMaster] = 0;", other)

    def test_repair_recipe_uses_the_same_npc_room_and_authoring_export(self):
        from adventure_studio.core import execute

        base = canonical_story_json(story_before_repair())
        raw = add_room_item(base, "Workshop", "Wire", "Draht", "Kupferdraht", "pickup").story_json
        raw = add_room_item(raw, "Workshop", "BrokenFuse", "Defekte Sicherung", "Durchgebrannt", "pickup").story_json
        edit = add_inventory_recipe(raw, "RepairFuse", "Sicherung repariert", "Wire", "BrokenFuse",
                                    "RepairedFuse", "Reparierte Sicherung", "Wieder leitend")
        self.assertFalse(edit.report.export_warning)
        raw = edit.story_json
        for item, x in (("Wire", 85), ("BrokenFuse", 190)):
            raw = change_position(raw, item, x, 100).story_json
        story = parse_story_document(raw)
        self.assertEqual(story, parse_story_document(canonical_story_json(story)))
        project = compile_story(story)
        state = project.initial
        for action in ("talk:HarborMaster", "take:HarborNote", "solve:OpenWorkshop",
                       "take:Wire", "take:BrokenFuse", "combine:RepairFuse"):
            state = execute(project, state, action)
        self.assertFalse(dict(state)["item.Wire"])
        self.assertFalse(dict(state)["item.BrokenFuse"])
        for item in ("WorkshopKey", "HarborNote", "RepairedFuse"):
            self.assertTrue(dict(state)["item." + item])
        with self.assertRaisesRegex(ValueError, "unavailable"):
            execute(project, state, "combine:RepairFuse")
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
            restored, native = parse_studio_project(saved)
            composed = compose_story_project(restored, native)
            self.assertEqual(canonical_studio_project(restored, composed), saved)
            document = parse_document(composed)
            harbor, workshop = document.rooms
            self.assertEqual(harbor.combine_rules, ())
            self.assertEqual(len(workshop.combine_rules), 1)
            rule = workshop.combine_rules[0]
            self.assertEqual((rule.first_id, rule.second_id, rule.result_id),
                             ("Wire", "BrokenFuse", "RepairedFuse"))
            self.assertEqual(harbor.use_rules[0].item_id, "WorkshopKey")
            self.assertEqual(next(a for a in document.actors if a.id == "SpeakerHarborMaster").talk_hotspot,
                             "HarborMaster")
            source = scummc_room_source(workshop)
            self.assertIn("setObjectOwner(Wire, 0)", source)
            self.assertIn("setObjectOwner(BrokenFuse, 0)", source)
            self.assertIn("pickupObject(RepairedFuse, VAR_ROOM)", source)
            self.assertIn("setObjectState(RepairedFuse, 0);", source)
            self.assertNotIn("setObjectState(RepairedFuse, 1);", source)
            self.assertIn("if(objB == Wire", source)
            self.assertIn("if(objB == BrokenFuse", source)
            result = source.split("object RepairedFuse {", 1)[1]
            self.assertIn("state = 0;", result)

    def test_local_fuse_use_in_last_room_survives_studio_round_trip(self):
        story = two_room_story()
        from adventure_studio.core import execute

        project = compile_story(story)
        state = project.initial
        for action in ("talk:HarborMaster", "take:HarborNote", "solve:OpenWorkshop"):
            state = execute(project, state, action)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            execute(project, state, "solve:RestorePower")
        for action in ("take:Wire", "take:BrokenFuse", "combine:RepairFuse", "solve:RestorePower"):
            state = execute(project, state, action)
        self.assertTrue(dict(state)["puzzle.RestorePower"])
        raw = canonical_story_json(story)
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
            restored, native = parse_studio_project(saved)
            self.assertTrue(parse_document(native).rooms[1].use_rules[0].consume_item)
            reset = author_use_consumption(native, "Workshop", "DoorLocalRestorePower", False)
            self.assertFalse(parse_document(reset).rooms[1].use_rules[0].consume_item)
            updated = author_use_consumption(reset, "Workshop", "DoorLocalRestorePower", True)
            self.assertEqual(updated, native)
            saved = canonical_studio_project(restored, updated)
            restored, native = parse_studio_project(saved)
            composed = compose_story_project(restored, native)
            self.assertEqual(canonical_studio_project(restored, composed), saved)
            harbor, workshop = parse_document(composed).rooms
            rule, = workshop.use_rules
            self.assertEqual((rule.item_id, rule.target_id, rule.consume_item, rule.open_target),
                             ("RepairedFuse", "DoorLocalRestorePower", True, True))
            target = next(h for h in workshop.hotspots if h.id == rule.target_id)
            self.assertIsNone(target.exit_destination)
            self.assertEqual(target.label, "Sicherungskasten")
            self.assertEqual((target.x, target.y), (24, 100))
            self.assertIsNotNone(target.open_sprite_pixels)
            self.assertFalse(harbor.use_rules[0].consume_item)
            source = scummc_room_source(workshop)
            self.assertIn("getObjectOwner(RepairedFuse) == VAR_EGO", source)
            self.assertIn("setObjectOwner(RepairedFuse, 0);", source)
            self.assertIn("setObjectState(objA,2);", source)

    def test_four_room_route_uses_free_passages_without_extra_inventory(self):
        from adventure_studio.export_compatibility import assess_export
        from adventure_studio.studio_preview import preview_room_width

        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        self.assertTrue(assess_export(story).exportable)
        raw = canonical_story_json(story)
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
            restored, native = parse_studio_project(saved)
            composed = compose_story_project(restored, native)
            self.assertEqual(canonical_studio_project(restored, composed), saved)
            document = parse_document(composed)
            self.assertEqual(tuple(r.name for r in document.rooms),
                             ("Harbor", "Workshop", "MachineRoom", "LanternRoom"))
            self.assertEqual(tuple(r.geometry.room_width for r in document.rooms),
                             tuple(preview_room_width(story, r.name) for r in document.rooms))
            for room, target, destination in (
                    ("Workshop", "Back2", "Harbor"),
                    ("Workshop", "Door2", "MachineRoom"),
                    ("MachineRoom", "Back3", "Workshop"),
                    ("MachineRoom", "Door3", "LanternRoom"),
                    ("LanternRoom", "Back4", "MachineRoom")):
                asset = next(r for r in document.rooms if r.name == room)
                hotspot = next(h for h in asset.hotspots if h.id == target)
                self.assertEqual(hotspot.exit_destination, destination)
                self.assertIsNone(hotspot.open_sprite_pixels)
                self.assertNotIn(target, [rule.target_id for rule in asset.use_rules])
                self.assertIn(f"startRoom({destination});", scummc_room_source(asset))
            self.assertEqual({h.id for r in document.rooms for h in r.hotspots if h.pickup},
                             {i.id for i in story.items if i.role in ("pickup", "crafted")})
            self.assertEqual(document.rooms[0].use_rules[0].item_id, "WorkshopKey")
            self.assertTrue(document.rooms[1].use_rules[0].consume_item)
            self.assertTrue(all(r.authored_background for r in document.rooms))

    def test_lighthouse_walkable_rooms_survive_save_reload_and_native_export(self):
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            export_document(document, directory / "resources")
            for room in document.rooms:
                with self.subTest(room=room.name):
                    box, = room.walkboxes
                    right = room.geometry.room_width - 24
                    self.assertEqual(box.corners, ((24, 80), (right, 80),
                                                    (right, 145), (24, 145)))
                    data = (directory / "resources" / f"{room.name}.box").read_bytes()
                    import struct
                    self.assertEqual(data[:4], b"boxd")
                    self.assertEqual(struct.unpack_from("<8h", data, 9),
                                     (24, 80, right, 80, right, 145, 24, 145))
                    self.assertIn(b"BOXM", data)
                    self.assertIn("setActorFollowBoxes();", scummc_room_source(room))
                    self.assertNotIn("setActorIgnoreBoxes();", scummc_room_source(room))
                    self.assertTrue(24 <= room.ego_start_x <= right)
                    self.assertTrue(80 <= room.ego_start_y <= 145)
                    for hotspot in room.hotspots:
                        if hotspot.exit_destination:
                            destination = next(r for r in document.rooms
                                               if r.name == hotspot.exit_destination)
                            x, y = hotspot.arrival_position
                            self.assertTrue(24 <= x <= destination.geometry.room_width - 24)
                            self.assertTrue(80 <= y <= 145)

    def test_machine_foreground_survives_studio_roundtrip_and_native_export(self):
        from PIL import Image

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            machine = next(r for r in document.rooms if r.name == "MachineRoom")
            plane, = machine.zplanes
            self.assertEqual(plane.index, 1)
            self.assertEqual(machine.walkboxes[0].mask, 1)
            for x, y, expected in ((184, 80, 1), (60, 80, 0), (240, 80, 0),
                                   (184, 150, 0)):
                self.assertEqual(plane.pixels[y * 320 + x], expected)
            resources = directory / "resources"
            export_document(document, resources)
            with Image.open(resources / "MachineRoomZ01.bmp") as mask:
                self.assertEqual(mask.convert("L").getpixel((184, 80)), 255)
                self.assertEqual(mask.convert("L").getpixel((240, 80)), 0)
            self.assertEqual((resources / "MachineRoom.box").read_bytes()[25], 1)
            self.assertIn('"MachineRoomZ01.bmp"', (resources / "MachineRoom.scc").read_text())

    def test_lantern_perspective_survives_studio_roundtrip_and_native_export(self):
        import struct
        from adventure_studio.scumm_assets import ScaleCurve

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            composed = compose_story_project(story, native)
            self.assertEqual(canonical_studio_project(story, composed), saved)
            document = parse_document(composed)
            lantern = next(r for r in document.rooms if r.name == "LanternRoom")
            self.assertEqual(lantern.scale_curves, (ScaleCurve(1, 80, 70, 255, 155),))
            self.assertEqual(lantern.walkboxes[0].scale_slot, 1)
            resources = directory / "resources"
            export_document(document, resources)
            data = (resources / "LanternRoom.box").read_bytes()
            self.assertEqual(struct.unpack_from("<H", data, 27)[0], 0x8000)
            scal = data.index(b"SCAL")
            self.assertEqual(struct.unpack_from("<HHHH", data, scal + 8),
                             (80, 70, 255, 155))
            self.assertEqual(data[scal + 16:scal + 40], bytes(24))

    def test_lantern_switch_uses_existing_power_state_across_rooms(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import set_sequence_condition

        raw = EXAMPLE.read_text(encoding="utf-8")
        with TemporaryDirectory() as temporary:
            saved = author_project(raw, Path(temporary))
            story_raw, guarded = parse_studio_project(saved)
            identity = "LanternRoom|LightSwitch|Push"
            native = set_sequence_condition(
                guarded, identity + "|Workshop::DoorLocalRestorePower|2", None, None)
            for target, state in (("Missing::DoorLocalRestorePower", 2),
                                  ("Workshop::Missing", 2),
                                  ("Workshop::DoorLocalRestorePower", 3),
                                  ("LanternRoom::LampCover", 1),
                                  ("Workshop::DoorLocalRestorePower::Extra", 2)):
                with self.subTest(target=target, state=state), self.assertRaises(ValueError):
                    set_sequence_condition(native, identity, target, state)
                with self.subTest(second=target, state=state), self.assertRaises(ValueError):
                    set_sequence_condition(native, identity, "LampCover", 1,
                                           second_target=target, second_value=state)
            combined = set_sequence_condition(native, identity, "LampCover", 1,
                                              second_target="Workshop::DoorLocalRestorePower", second_value=2)
            doc = parse_document(combined)
            lantern = doc.rooms[-1]
            source = inject_interaction_sequences(scummc_room_source(lantern), lantern.name,
                         doc.interaction_sequences, doc.actors, doc.costumes, lantern)
            self.assertIn("(getObjectState(LampCover) == 1) && (getObjectState(Workshop::DoorLocalRestorePower) == 2)", source)
            self.assertEqual(source.count("object Workshop::DoorLocalRestorePower;"), 1)
            guarded = set_sequence_condition(native, identity, "Workshop::DoorLocalRestorePower", 2)
            saved = canonical_studio_project(story_raw, guarded)
            restored_story, restored = parse_studio_project(saved)
            composed = compose_story_project(restored_story, restored)
            self.assertEqual(canonical_studio_project(restored_story, composed), saved)
            document = parse_document(composed)
            light = next(s for s in document.interaction_sequences if s.hotspot_id == "LightSwitch")
            self.assertEqual(light.condition_hotspot_id, "Workshop::DoorLocalRestorePower")
            lantern = next(r for r in document.rooms if r.name == "LanternRoom")
            source = inject_interaction_sequences(scummc_room_source(lantern), lantern.name,
                         document.interaction_sequences, document.actors, document.costumes, lantern)
            self.assertIn("object Workshop::DoorLocalRestorePower;", source)
            self.assertLess(source.index("object Workshop::DoorLocalRestorePower;"),
                            source.index("room LanternRoom {"))
            self.assertIn("if(getObjectState(Workshop::DoorLocalRestorePower) != 2) return;", source)
            self.assertIn("setObjectState(LampCover,0);", source)
            cover = next(h for h in lantern.hotspots if h.id == "LampCover")
            self.assertEqual((cover.x, cover.y), (160, 64))
            self.assertEqual(lantern.palette[lantern.pixels[70 * 320 + 168]], (255, 220, 75))

    def test_harbor_master_confirms_light_only_after_success(self):
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition

        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
            story_raw, native = parse_studio_project(saved)
            # A TalkTo alternative must be created with its guard, not as
            # an intermediate unconditional override of the existing dialogue.
            with self.assertRaisesRegex(ValueError, "TalkTo"):
                append_sequence_step(
                    native, "Harbor", "HarborMaster", "TalkTo", "Gesprochene Zeile",
                    "SpeakerHarborMaster", None, None, None, subtitle="Unbewacht")
            with self.assertRaisesRegex(ValueError, "TalkTo"):
                set_sequence_condition(native,
                    "Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0", None, None)
            saved = canonical_studio_project(story_raw, native)
            restored_story, restored = parse_studio_project(saved)
            composed = compose_story_project(restored_story, restored)
            self.assertEqual(canonical_studio_project(restored_story, composed), saved)
            document = parse_document(composed)
            harbor = document.rooms[0]
            source = inject_interaction_sequences(
                scummc_room_source(harbor), harbor.name, document.interaction_sequences,
                document.actors, document.costumes, harbor)
            npc = source.split("object HarborMaster {", 1)[1]
            npc = npc.split("    object ", 1)[0]
            self.assertEqual(npc.count("case TalkTo:"), 1)
            guard = npc.index("if(getObjectState(LanternRoom::LampCover) == 0)")
            success = npc.index('actorSay(SpeakerHarborMaster,"Das Leuchtfeuer brennt wieder!")')
            fallback = npc.index("Hier ist der Werkstattschluessel.")
            reward = npc.index("pickupObject(WorkshopKey,VAR_ROOM);")
            self.assertLess(guard, success)
            self.assertLess(success, fallback)
            self.assertLess(fallback, reward)
            self.assertIn("return;", npc[success:fallback])
            self.assertIn("if(getObjectOwner(WorkshopKey) == 0xF && getObjectState(WorkshopKey) == 0)", npc)
            self.assertNotIn("startSound(None)", npc)
            self.assertNotIn("stopSound(None)", npc)
            self.assertIn("waitForMessage();", npc[success:fallback])
            from adventure_studio.studio_sequences import set_sequence_skippable
            skippable = parse_document(set_sequence_skippable(
                composed, "Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0", True))
            skipped_source = inject_interaction_sequences(
                scummc_room_source(harbor), harbor.name, skippable.interaction_sequences,
                skippable.actors, skippable.costumes, harbor)
            self.assertNotIn("stopSound(None)", skipped_source)
            with self.assertRaises(ValueError):
                append_sequence_step(native, "LanternRoom", "LightSwitch", "TalkTo",
                                     "Gesprochene Zeile", None, None, None, None,
                                     subtitle="Kein Dialog", condition_target="LampCover", condition_state=0)

    def test_actual_game_end_requires_success_dialogue_not_room_entry(self):
        import json
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import export_document
        from adventure_studio.studio_sequences import append_selected_sequence_step

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story_raw, native = parse_studio_project(saved)
            identity = "Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0"
            from adventure_studio.scumm_project import EndGameStep
            from adventure_studio.studio_sequences import set_sequence_skippable, sequence_step_fields
            sequence = next(s for s in parse_document(native).interaction_sequences
                            if s.hotspot_id == "HarborMaster")
            self.assertIsInstance(sequence.steps[-1], EndGameStep)
            self.assertEqual(sequence_step_fields(native, identity, len(sequence.steps) - 1)[0], "Spiel beenden")
            with self.assertRaises(ValueError):
                append_selected_sequence_step(native, identity, "Warten", None, None, None, 1)
            saved = canonical_studio_project(story_raw, native)
            restored_story, restored = parse_studio_project(saved)
            composed = compose_story_project(restored_story, restored)
            self.assertEqual(canonical_studio_project(restored_story, composed), saved)
            document = parse_document(composed)
            export_document(document, directory / "resources")
            goal = json.loads((directory / "resources" / "game-goal.json").read_text())
            self.assertEqual((goal["condition"], goal["room_id"], goal["hotspot_id"], goal["verb"]),
                             ("end_game", "Harbor", "HarborMaster", "TalkTo"))
            self.assertTrue(goal["fixture_combinations"])
            self.assertEqual(goal["endings"][0]["condition_hotspot_id"], "LanternRoom::LampCover")
            self.assertEqual(goal["endings"][0]["condition_state"], 0)
            self.assertNotIn("fixture_probe_rgb", goal)
            for room in document.rooms:
                source = inject_interaction_sequences(
                    scummc_room_source(room), room.name, document.interaction_sequences,
                    document.actors, document.costumes, room)
                if room.name != "Harbor":
                    self.assertNotIn("shutdown();", source)
                    continue
                npc = source.split("object HarborMaster {", 1)[1].split("    object ", 1)[0]
                self.assertEqual(npc.count("shutdown();"), 1)
                guard = npc.index("if(getObjectState(LanternRoom::LampCover) == 0)")
                speech = npc.index('actorSay(SpeakerHarborMaster,"Das Leuchtfeuer brennt wieder!")')
                wait = npc.index("waitForMessage();", speech)
                ending = npc.index("shutdown();")
                fallback = npc.index("Hier ist der Werkstattschluessel.")
                self.assertTrue(guard < speech < wait < ending < fallback)
                skippable = parse_document(set_sequence_skippable(composed, identity, True))
                skipped = inject_interaction_sequences(
                    scummc_room_source(room), room.name, skippable.interaction_sequences,
                    skippable.actors, skippable.costumes, room)
                self.assertEqual(skipped.count("shutdown();"), 1)
                self.assertLess(skipped.index("} override {"), skipped.index("shutdown();"))

            # A native project may define more than one explicit ending;
            # it does not need the legacy demo arrival caption at all.
            alternate = parse_document(append_selected_sequence_step(
                composed, "LanternRoom|LightSwitch|Push|Workshop::DoorLocalRestorePower|2",
                "Spiel beenden", None, None, None, None))
            from adventure_studio.scumm_project import canonical_json
            alternate = replace(alternate, rooms=tuple(
                replace(room, goal_text=None) for room in alternate.rooms))
            alternate = parse_document(canonical_json(alternate))
            export_document(alternate, directory / "alternate-resources")
            manifest = json.loads((directory / "alternate-resources" / "game-goal.json").read_text())
            self.assertEqual(manifest["condition"], "end_game")
            self.assertNotIn("room_id", manifest)
            self.assertEqual({(e["room_id"], e["hotspot_id"], e["verb"])
                              for e in manifest["endings"]},
                             {("Harbor", "HarborMaster", "TalkTo"),
                              ("LanternRoom", "LightSwitch", "Push")})

    def test_inventory_color_evidence_rejects_used_background_and_sprite_collisions(self):
        import json
        from adventure_studio.scumm_dialogue_probe import validate_lighthouse_inventory_colors

        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
            story, native = parse_studio_project(saved)
            project = parse_document(compose_story_project(story, native))
            export_document(project, directory / "resources")
            manifest = json.loads((directory / "resources" / "game-goal.json").read_text())
            recipe, = manifest["fixture_combinations"]
            reward = (255, 220, 75)
            note = (225, 80, 180)

            def validate(document=project, combination=recipe):
                return validate_lighthouse_inventory_colors(document, combination, reward, note)

            self.assertEqual(len(validate()), 5)
            # An otherwise conflicting replacement graphic is harmless
            # while native entry hides the bound talk object. Test this by
            # deliberately recoloring that object's legacy sprite.
            harbor = next(r for r in project.rooms if r.name == "Harbor")
            fallback = next(h for h in harbor.hotspots if h.id == "HarborMaster")
            fallback = replace(fallback, sprite_pixels=bytes([harbor.palette.index(reward)])
                               * len(fallback.sprite_pixels))
            hidden = replace(project, rooms=tuple(
                replace(r, hotspots=tuple(fallback if h.id == fallback.id else h
                                          for h in r.hotspots)) if r.name == harbor.name else r
                for r in project.rooms))
            validate(hidden)
            unbound = replace(hidden, actors=tuple(replace(actor, talk_hotspot=None)
                                                   for actor in hidden.actors))
            with self.assertRaisesRegex(ValueError, "Harbor/HarborMaster.*WorkshopKey"):
                validate(unbound)
            workshop = next(r for r in project.rooms if r.name == "Workshop")
            wire = next(h for h in workshop.hotspots if h.id == "Wire")
            wire_rgb = workshop.palette[wire.sprite_pixels[0]]

            def with_room(room):
                return replace(project, rooms=tuple(room if r.name == room.name else r
                                                    for r in project.rooms))

            # A matching palette entry is harmless when unused.
            alias = tuple(min(255, v + 10) for v in wire_rgb)
            extended = replace(workshop, palette=workshop.palette + (alias,))
            validate(with_room(extended))
            contaminated = replace(extended, pixels=bytes([len(workshop.palette)]) * len(workshop.pixels))
            with self.assertRaisesRegex(ValueError, "Workshop.*background.*Wire"):
                validate(with_room(contaminated))
            other = next(h for h in workshop.hotspots if h.id == "DoorLocalRestorePower")
            sprite = replace(other, open_sprite_pixels=bytes([wire.sprite_pixels[0]]) * len(other.open_sprite_pixels))
            with self.assertRaisesRegex(ValueError, "Workshop.*DoorLocalRestorePower.*Wire"):
                validate(with_room(replace(workshop, hotspots=tuple(
                    sprite if h.id == other.id else h for h in workshop.hotspots))))
            bad_recipe = {**recipe, "result": {**recipe["result"], "rgb": list(wire_rgb)}}
            with self.assertRaisesRegex(ValueError, "RepairedFuse"):
                validate(combination=bad_recipe)
            # The lamp deliberately uses the key color in another room.
            # That world color is not a Harbor or Workshop inventory pickup.
            lantern = next(r for r in project.rooms if r.name == "LanternRoom")
            self.assertIn(reward, {lantern.palette[i] for i in set(lantern.pixels)})

    def test_invalid_giver_is_rejected(self):
        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        for giver in ("MissingNPC", "WorkshopKey"):
            with self.subTest(giver=giver), self.assertRaisesRegex(ValueError, "giver"):
                validate_story(replace(story, items=(replace(story.items[0], given_by=giver), *story.items[1:])))

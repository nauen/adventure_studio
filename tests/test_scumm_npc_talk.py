"""Persist, validate and compile native Actor-to-dialogue links."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_actor_talk_bindings
from adventure_studio.scumm_npc_talk_probe import NPC_RGB, author_npc_talk_project
from adventure_studio.scumm_dialogue_probe import _bound_actor_measure
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import add_actor, move_actor, set_actor_talk_target
from adventure_studio.studio_sequences import compose_story_project


class NativeNpcTalkTests(unittest.TestCase):
    def test_bound_actor_pixel_measure_rejects_corner_and_ego_palette(self):
        from PIL import Image, ImageDraw
        region = (600, 300, 644, 370)
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            frame = Image.new("RGB", (1024, 768), (70, 130, 190))
            draw = ImageDraw.Draw(frame)
            draw.rectangle((192, 184, 213, 193), fill=NPC_RGB)
            draw.rectangle((568, 400, 613, 427), fill=NPC_RGB)
            frame.save(directory / "scummvm-before.png")
            self.assertEqual(_bound_actor_measure(directory, "before", NPC_RGB, region),
                             (0, None))
            draw.rectangle((608, 308, 635, 365), fill=NPC_RGB)
            frame.save(directory / "scummvm-before.png")
            self.assertEqual(_bound_actor_measure(directory, "before", NPC_RGB, region),
                             (1624, (621, 336)))

    def test_link_roundtrip_sync_reset_and_native_source(self):
        with tempfile.TemporaryDirectory() as directory:
            story, raw = author_npc_talk_project(
                Path("examples/mini_story.json").read_text(), Path(directory))
        doc = parse_document(raw)
        self.assertEqual(doc.actors[0].talk_hotspot, "HarborKeeper")
        self.assertEqual(compose_story_project(story, raw), raw)
        room = doc.rooms[0]
        source = scummc_room_source(room)
        native = inject_actor_talk_bindings(source, room.name, doc.actors)
        self.assertIn("actorObject[CustomKeeper] = HarborKeeper;", native)
        self.assertIn("setObjectState(HarborKeeper,0);", native)
        self.assertIn("setObjectClass(HarborKeeper,[160]);", native)
        self.assertIn("case TalkTo:", native)
        destination = doc.rooms[1]
        self.assertIn("actorObject[CustomKeeper] = 0;",
                      inject_actor_talk_bindings(scummc_room_source(destination),
                                                 destination.name, doc.actors))
        reset = parse_document(set_actor_talk_target(raw, "CustomKeeper", None, None))
        self.assertIsNone(reset.actors[0].talk_hotspot)
        self.assertEqual(inject_actor_talk_bindings(source, room.name, reset.actors), source)
        for wrong_room, wrong_target in (("Cellar", "HarborKeeper"), ("Harbor", "Key"),
                                          ("Harbor", "Missing")):
            with self.assertRaises(ValueError):
                set_actor_talk_target(raw, "CustomKeeper", wrong_room, wrong_target)
        with self.assertRaises(ValueError):
            set_actor_talk_target(raw, "Unknown", "Harbor", "HarborKeeper")
        with self.assertRaises(ValueError):
            set_actor_talk_target(raw, "CustomKeeper", "Harbor", None)
        with self.assertRaises(ValueError):
            move_actor(raw, "CustomKeeper", destination.name, 100, 100, "S")
        moved = parse_document(move_actor(raw, "CustomKeeper", room.name, 220, 105, "S"))
        self.assertEqual(moved.actors[0].talk_hotspot, "HarborKeeper")

    def test_multiple_independent_links_and_duplicate_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            _, raw = author_npc_talk_project(
                Path("examples/mini_story.json").read_text(), Path(directory))
        doc = parse_document(raw)
        room = doc.rooms[0]
        target = next(h for h in room.hotspots if h.id == "HarborKeeper")
        # Two additional distinct Talk objects, not hardcoded Actor slots.
        room = replace(room, hotspots=(*room.hotspots,
            replace(target, id="OtherNpc", x=110, talk_lines=("Hello.",)),
            replace(target, id="ThirdNpc", x=135, talk_lines=("Good day.",))))
        raw = canonical_json(replace(doc, rooms=(room, *doc.rooms[1:])))
        for actor_id, hotspot_id, x in (("SecondKeeper", "OtherNpc", 110),
                                       ("ThirdKeeper", "ThirdNpc", 135)):
            raw = add_actor(raw, actor_id, "CustomKeeperCostume", room.name, x, 105, "S", actor_id)
            raw = set_actor_talk_target(raw, actor_id, room.name, hotspot_id)
        doc = parse_document(raw)
        source = inject_actor_talk_bindings(scummc_room_source(room), room.name, doc.actors)
        for actor in doc.actors:
            self.assertEqual(source.count(f"actorObject[{actor.id}] = {actor.talk_hotspot};"), 1)
        with self.assertRaises(ValueError):
            set_actor_talk_target(raw, "SecondKeeper", room.name, "HarborKeeper")
        with self.assertRaises(ValueError):
            canonical_json(replace(doc, rooms=(replace(room, hotspots=tuple(
                h for h in room.hotspots if h.id != "OtherNpc")), *doc.rooms[1:])))


if __name__ == "__main__":
    unittest.main()

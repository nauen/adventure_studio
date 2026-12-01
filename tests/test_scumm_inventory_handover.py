"""Compatibility, persistence and source checks for consumption on a native Use rule."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from adventure_studio.scumm_assets import (destination_fixture, scrolling_fixture,
                                          scummc_room_source)
from adventure_studio.scumm_inventory_handover_probe import author_handover_project
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import author_use_consumption, compose_story_project


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class InventoryHandoverTests(unittest.TestCase):
    def setUp(self):
        self.story = (EXAMPLES / "mini_story_chain.json").read_text(encoding="utf-8")
        self.raw = compose_story_project(self.story)

    def test_roundtrip_sync_reset_and_native_owner_guard(self):
        story, updated = parse_studio_project(author_handover_project(self.story))
        self.assertEqual(compose_story_project(story, updated), updated)
        before = parse_document(self.raw)
        after = parse_document(updated)
        self.assertEqual(before.rooms[0], after.rooms[0])
        rule = after.rooms[1].use_rules[0]
        self.assertEqual(rule, replace(before.rooms[1].use_rules[0], consume_item=True))
        self.assertNotIn('"consume_item"', self.raw)
        source = scummc_room_source(after.rooms[1])
        self.assertIn("if(objB == Badge && getObjectOwner(Badge) == VAR_EGO)", source)
        self.assertEqual(source.count("setObjectOwner(Badge, 0);"), 1)
        self.assertNotIn("setObjectOwner(Key, 0);", source)
        self.assertNotIn("setObjectOwner(Badge, 0);", scummc_room_source(before.rooms[1]))
        self.assertEqual(author_use_consumption(updated, "Cellar", "Door2", False), self.raw)
        both = author_use_consumption(updated, "Harbor", "Door", True)
        self.assertEqual(sum(r.consume_item for room in parse_document(both).rooms
                             for r in room.use_rules), 2)
        self.assertEqual(compose_story_project(self.story, both), both)

    def test_generated_use_rules_show_both_consumption_states(self):
        from adventure_studio.studio_gradio import inventory_handover_summary

        self.assertIn("Harbor: Key → Door (behalten)", inventory_handover_summary(self.raw))
        self.assertIn("Cellar: Badge → Door2 (behalten)", inventory_handover_summary(self.raw))
        updated = author_use_consumption(self.raw, "Cellar", "Door2", True)
        self.assertIn("Cellar: Badge → Door2 (verbrauchen)", inventory_handover_summary(updated))
        self.assertIn("Harbor: Key → Door (behalten)", inventory_handover_summary(updated))
        kept = author_use_consumption(updated, "Cellar", "Door2", False)
        self.assertEqual(inventory_handover_summary(kept), inventory_handover_summary(self.raw))
        self.assertEqual(inventory_handover_summary(None), "Keine")

    def test_multiple_independent_rules_and_additional_requirement(self):
        base = scrolling_fixture()
        key = next(h for h in base.hotspots if h.id == "Key")
        door = next(h for h in base.hotspots if h.id == "Door")
        rule = base.use_rules[0]
        room = replace(base, hotspots=base.hotspots + tuple(
            h for i in range(2, 5) for h in (
                replace(key, id=f"Key{i}", x=key.x + 24 * (i - 1)),
                replace(door, id=f"Door{i}", x=door.x + 24 * (i - 1), exit_destination=None))),
            use_rules=(replace(rule, requires_inventory=("Key2",)),) + tuple(
                replace(rule, item_id=f"Key{i}", target_id=f"Door{i}") for i in range(2, 5)))
        raw = canonical_json(GameDocument("Handover", (room, destination_fixture())))
        for target in ("Door", "Door2", "Door3", "Door4"):
            raw = author_use_consumption(raw, room.name, target, True)
        source = scummc_room_source(parse_document(raw).rooms[0])
        self.assertIn("if(objB == Key && getObjectOwner(Key) == VAR_EGO && getObjectOwner(Key2) == VAR_EGO)", source)
        for item in ("Key", "Key2", "Key3", "Key4"):
            self.assertEqual(source.count(f"setObjectOwner({item}, 0);"), 1)
        self.assertEqual(sum(r.consume_item for r in parse_document(raw).rooms[0].use_rules), 4)

    def test_invalid_flags_targets_and_stale_story(self):
        for room, target, value in (("Missing", "Door", True), ("Harbor", "Key", True),
                                    ("Harbor", "Door", 1), ("Harbor", "Door", None)):
            with self.subTest(room=room, target=target, value=value), self.assertRaises(ValueError):
                author_use_consumption(self.raw, room, target, value)
        for invalid in (1, None, "true"):
            data = json.loads(self.raw)
            data["rooms"][0]["use_rules"][0]["consume_item"] = invalid
            with self.assertRaises(ValueError):
                parse_document(json.dumps(data))
        updated = author_use_consumption(self.raw, "Cellar", "Door2", True)
        with self.assertRaisesRegex(ValueError, "removed native Use consumption target"):
            compose_story_project((EXAMPLES / "mini_story.json").read_text(encoding="utf-8"), updated)
        two_items = (EXAMPLES / "mini_story_two_items.json").read_text(encoding="utf-8")
        old = author_use_consumption(compose_story_project(two_items), "Harbor", "Door", True)
        changed = json.loads(two_items)
        changed["story"]["puzzles"][0]["requires"].reverse()
        with self.assertRaisesRegex(ValueError, "changed native Use consumption source"):
            compose_story_project(json.dumps(changed), old)
        room = parse_document(updated).rooms[1]
        with self.assertRaisesRegex(ValueError, "reversible walkbox gate cannot consume"):
            scummc_room_source(replace(room, use_rules=(replace(
                room.use_rules[0], reversible_walkbox=True),)))


if __name__ == "__main__":
    unittest.main()

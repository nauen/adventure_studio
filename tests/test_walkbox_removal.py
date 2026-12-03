"""Removing one room polygon cannot move a puzzle gate to another polygon."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_room_box_connections, author_room_walkbox
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from examples.build_lighthouse import EXAMPLE, author_project


def source():
    raw = canonical_json(GameDocument("Boxes", (scrolling_fixture(), destination_fixture())))
    for index, (left, top, right, bottom) in enumerate(
            ((20, 70, 100, 145), (100, 70, 180, 145), (180, 70, 260, 145),
             (20, 145, 100, 175)), 1):
        raw = author_room_walkbox(raw, "Harbor", index,
                                  f"{left},{top}; {right},{top}; {right},{bottom}; {left},{bottom}")
    return author_room_box_connections(raw, "Harbor", "1-2;2-3;1-4")


class WalkboxRemovalTests(unittest.TestCase):
    def test_middle_box_disconnects_old_next_hop_without_changing_other_edges(self):
        raw = source()
        before = parse_document(raw)
        after = parse_document(remove_room_walkbox(raw, "Harbor", 2))
        old, room = before.rooms[0], after.rooms[0]
        self.assertEqual(room.walkboxes, (old.walkboxes[0], *old.walkboxes[2:]))
        self.assertEqual(room.box_routes, (
            (0, None, None, None), (None, 1, None, 3),
            (None, None, 2, None), (None, 1, None, 3),
        ))
        self.assertEqual(after.rooms[1], before.rooms[1])

    def test_gate_requires_explicit_detach_and_other_gate_follows_its_box(self):
        document = parse_document(source())
        harbor = document.rooms[0]
        door = replace(harbor.hotspots[1], exit_destination=None)
        rule = replace(harbor.use_rules[0], unlock_walkbox=3, reversible_walkbox=True)
        room = replace(harbor, hotspots=(harbor.hotspots[0], door), use_rules=(rule,))
        raw = canonical_json(replace(document, rooms=(room, document.rooms[1])))
        with self.assertRaisesRegex(ValueError, "Door"):
            remove_room_walkbox(raw, "Harbor", 3)
        edited = parse_document(remove_room_walkbox(raw, "Harbor", 2)).rooms[0]
        self.assertEqual(edited.use_rules, (replace(rule, unlock_walkbox=2),))
        self.assertEqual(edited.walkboxes[1], room.walkboxes[2])

    def test_custom_routing_is_not_silently_normalized(self):
        document = parse_document(source())
        harbor = document.rooms[0]
        matrix = [list(row) for row in harbor.box_routes]
        matrix[4][1] = None  # imported asymmetric topology
        room = replace(harbor, box_routes=tuple(tuple(row) for row in matrix))
        raw = canonical_json(replace(document, rooms=(room, document.rooms[1])))
        with self.assertRaisesRegex(ValueError, "BOXM"):
            remove_room_walkbox(raw, "Harbor", 2)

    def test_deliberate_last_removal_uses_existing_free_walking_export(self):
        raw = canonical_json(GameDocument("NoBoxes", (scrolling_fixture(), destination_fixture())))
        raw = author_room_walkbox(raw, "Harbor", 1, "20,70; 100,70; 100,145; 20,145")
        room = parse_document(remove_room_walkbox(raw, "Harbor", 1)).rooms[0]
        self.assertEqual(room.walkboxes, ())
        self.assertIn("setActorIgnoreBoxes();", scummc_room_source(room))

    def test_lighthouse_removal_survives_combined_save_and_reopen(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
            original = next(r for r in parse_document(raw).rooms if r.name == "Workshop")
            raw = author_room_walkbox(raw, "Workshop", 2, "24,145; 104,145; 104,170; 24,170")
            raw = author_room_box_connections(raw, "Workshop", "1-2")
            raw = remove_room_walkbox(raw, "Workshop", 2)
            reopened_story, reopened_raw = parse_studio_project(canonical_studio_project(story, raw))
            actual = next(r for r in parse_document(reopened_raw).rooms if r.name == "Workshop")
            self.assertEqual(story, reopened_story)
            self.assertEqual(actual, original)

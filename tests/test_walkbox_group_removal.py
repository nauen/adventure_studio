"""A reviewed multi-selection deletes real polygons as one reversible edit."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_walkbox_history import WalkboxHistory, record_walkbox_edit, undo_walkbox_edit
from test_walkbox_query_history import arrangement, readings
from test_walkbox_removal import source


class GroupWalkboxRemovalTest(unittest.TestCase):
    def test_removal_keeps_remaining_indices_routes_and_direct_queries(self):
        from adventure_studio.studio_walkbox_lifecycle import remove_room_walkboxes

        before = arrangement()
        old = parse_document(before)
        edited = remove_room_walkboxes(before, "Harbor", (2, 1))
        actual = parse_document(edited)
        self.assertEqual(actual.rooms[0].walkboxes, old.rooms[0].walkboxes[2:])
        self.assertEqual(actual.rooms[1], old.rooms[1])
        self.assertEqual(actual.rooms[0].box_routes, ((0, None, None), (None, 1, None), (None, None, 2)))
        self.assertEqual(readings(edited)[0], 1)
        history = record_walkbox_edit(WalkboxHistory(), before, edited, "Harbor")
        restored, _ = undo_walkbox_edit(history, edited, "Harbor")
        self.assertEqual(restored, before)

    def test_any_referenced_polygon_or_invalid_selection_blocks_entire_edit(self):
        from adventure_studio.studio_walkbox_lifecycle import remove_room_walkboxes

        before = arrangement()
        with self.assertRaisesRegex(ValueError, "Door / Open"):
            remove_room_walkboxes(before, "Harbor", (1, 3))
        with self.assertRaises(ValueError):
            remove_room_walkboxes(before, "Harbor", (True, 2))
        with self.assertRaises(ValueError):
            remove_room_walkboxes(before, "Harbor", ())
        self.assertEqual(readings(before)[0], 3)

    def test_custom_routing_is_not_silently_normalized(self):
        from adventure_studio.studio_walkbox_lifecycle import remove_room_walkboxes

        before = parse_document(source())
        harbor = before.rooms[0]
        matrix = [list(row) for row in harbor.box_routes]
        matrix[4][1] = None
        edited = canonical_json(replace(before, rooms=(replace(harbor, box_routes=tuple(tuple(r) for r in matrix)),
                                                        before.rooms[1])))
        with self.assertRaisesRegex(ValueError, "BOXM"):
            remove_room_walkboxes(edited, "Harbor", (2, 3))

    def test_removal_preview_locks_scope_and_selection(self):
        from adventure_studio.studio_walkbox_group_controls import group_remove_preview

        raw = arrangement()
        review, updated = group_remove_preview(raw, "Harbor", ["1", "2"])
        revised, _ = group_remove_preview(raw, "Harbor", ["1"])
        self.assertNotEqual(review, revised)
        self.assertEqual(readings(updated)[0], 1)
        self.assertEqual(readings(raw)[0], 3)

"""Translate a corridor in one saved operation without breaking its routes."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_walkbox_history import WalkboxHistory, record_walkbox_edit, redo_walkbox_edit, undo_walkbox_edit
from adventure_studio import studio_walkbox_lifecycle

from test_studio_walkbox_exchange import source


class GroupWalkboxMoveTest(TestCase):
    def move(self, raw, selected, dx, dy):
        method = getattr(studio_walkbox_lifecycle, "translate_room_walkboxes", None)
        self.assertIsNotNone(method, "The walkbox editor cannot move a connected group atomically")
        return method(raw, "Harbor", selected, dx, dy)

    def test_move_both_connected_walkboxes_and_undo_as_one_action(self):
        raw = source(gated=True)
        changed = self.move(raw, (2, 1), 17, -8)
        before, after = parse_document(raw), parse_document(changed)
        room = before.rooms[0]
        self.assertEqual(after.rooms[0], replace(room, walkboxes=tuple(
            replace(box, corners=tuple((x + 17, y - 8) for x, y in box.corners)) for box in room.walkboxes)))
        self.assertEqual(after.rooms[1:], before.rooms[1:])
        self.assertEqual(after.interaction_sequences, before.interaction_sequences)
        history = record_walkbox_edit(WalkboxHistory(), raw, changed, "Harbor")
        restored, history = undo_walkbox_edit(history, changed, "Harbor")
        self.assertEqual(restored, raw)
        self.assertEqual(redo_walkbox_edit(history, restored, "Harbor")[0], changed)

    def test_reject_only_invalid_group_move_without_partial_write(self):
        raw = source()
        for selected, dx, dy, reason in (((1,), -12, 0, "1-2"),
                                          ((1, 2), -21, 0, "außerhalb"),
                                          ((1, 3), 0, 0, "vorhandene"),
                                          ((), 0, 0, "vorhandene")):
            with self.subTest(selected=selected, dx=dx, dy=dy), self.assertRaisesRegex(ValueError, reason):
                self.move(raw, selected, dx, dy)
        self.assertEqual(self.move(raw, (1, 2), 0, 0), raw)

    def test_preview_fingerprint_is_bound_to_the_actual_selection_and_offset(self):
        from adventure_studio.studio_walkbox_group_controls import group_move_preview

        raw = source()
        first, moved = group_move_preview(raw, "Harbor", ["1", "2"], 12.0, 10.0)
        self.assertEqual(moved, self.move(raw, (1, 2), 12, 10))
        second, _ = group_move_preview(raw, "Harbor", ["1", "2"], 12, 11)
        next_review, _ = group_move_preview(moved, "Harbor", ["1", "2"], 12, 10)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first, next_review)
        with self.assertRaisesRegex(ValueError, "ganze Pixel"):
            group_move_preview(raw, "Harbor", ["1", "2"], 12.5, 10)

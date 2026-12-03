"""Room-scoped walkbox undo leaves unrelated authoring changes in place."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_project import canonical_json, parse_document

from test_studio_walkbox_exchange import source


def edit_room(raw, update):
    document = parse_document(raw)
    first, second = document.rooms
    return canonical_json(replace(document, rooms=(update(first), second)))


def set_flags(raw, flags):
    return edit_room(raw, lambda r: replace(r, walkboxes=(r.walkboxes[0], replace(r.walkboxes[1], flags=flags))))


class WalkboxHistoryTests(unittest.TestCase):
    def module(self):
        try:
            from adventure_studio import studio_walkbox_history
        except ImportError:
            self.fail("Studio cannot undo and redo a saved room walkbox action")
        return studio_walkbox_history

    def test_removed_side_box_and_property_can_be_undone_and_redone(self):
        h = self.module()
        baseline = source()
        invisible = set_flags(baseline, 128)
        removed = edit_room(invisible, lambda r: replace(r, walkboxes=r.walkboxes[:1],
            box_routes=((0, None), (None, 1))))
        history = h.record_walkbox_edit(h.WalkboxHistory(), baseline, invisible, "Harbor")
        history = h.record_walkbox_edit(history, invisible, removed, "Harbor")
        restored, history = h.undo_walkbox_edit(history, removed, "Harbor")
        self.assertEqual(restored, invisible)
        restored, history = h.undo_walkbox_edit(history, restored, "Harbor")
        self.assertEqual(restored, baseline)
        restored, history = h.redo_walkbox_edit(history, restored, "Harbor")
        self.assertEqual(restored, invisible)
        restored, history = h.redo_walkbox_edit(history, restored, "Harbor")
        self.assertEqual(restored, removed)

    def test_updates_to_story_and_hotspots_survive_both_moves(self):
        h = self.module()
        before = source()
        after = set_flags(before, 128)
        history = h.record_walkbox_edit(h.WalkboxHistory(), before, after, "Harbor")
        current = edit_room(after, lambda r: replace(r, ego_start_x=90))
        result, history = h.undo_walkbox_edit(history, current, "Harbor")
        self.assertEqual(result, edit_room(before, lambda r: replace(r, ego_start_x=90)))
        result, _ = h.redo_walkbox_edit(history, result, "Harbor")
        self.assertEqual(result, current)

    def test_stale_geometry_or_room_is_never_overwritten_and_new_edit_loses_redo(self):
        h = self.module()
        before = source()
        after = set_flags(before, 128)
        history = h.record_walkbox_edit(h.WalkboxHistory(), before, after, "Harbor")
        with self.assertRaises(ValueError):
            h.undo_walkbox_edit(history, set_flags(after, 64), "Harbor")
        with self.assertRaises(ValueError):
            h.undo_walkbox_edit(history, after, "Cellar")
        restored, history = h.undo_walkbox_edit(history, after, "Harbor")
        self.assertEqual(h.record_walkbox_edit(history, restored, restored, "Harbor"), history)
        branch = h.record_walkbox_edit(history, restored, set_flags(restored, 8), "Harbor")
        with self.assertRaises(ValueError):
            h.redo_walkbox_edit(branch, set_flags(restored, 8), "Harbor")

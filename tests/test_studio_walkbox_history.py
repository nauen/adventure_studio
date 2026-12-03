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


    def test_gate_index_roundtrip_preserves_new_dialogue_text(self):
        h = self.module()
        def bind(room):
            door = replace(room.hotspots[1], exit_destination=None)
            rule = replace(room.use_rules[0], unlock_walkbox=2, reversible_walkbox=True)
            return replace(room, hotspots=(room.hotspots[0], door), use_rules=(rule,))
        before = edit_room(source(), bind)
        def remove_first(room):
            return replace(room, walkboxes=room.walkboxes[1:], box_routes=((0, None), (None, 1)),
                           use_rules=(replace(room.use_rules[0], unlock_walkbox=1),))
        after = edit_room(before, remove_first)
        history = h.record_walkbox_edit(h.WalkboxHistory(), before, after, "Harbor")
        current = edit_room(after, lambda r: replace(r, use_rules=(replace(r.use_rules[0], response="A new line."),)))
        restored, history = h.undo_walkbox_edit(history, current, "Harbor")
        room = parse_document(restored).rooms[0]
        self.assertEqual(len(room.walkboxes), 2)
        self.assertEqual((room.use_rules[0].unlock_walkbox, room.use_rules[0].response), (2, "A new line."))
        final, _ = h.redo_walkbox_edit(history, restored, "Harbor")
        self.assertEqual(final, current)


    def test_undo_restores_the_original_compressed_route_representation(self):
        h = self.module()
        from adventure_studio.studio_walkbox_exchange import (
            apply_room_walkbox_exchange, export_room_walkbox_exchange, preview_room_walkbox_exchange,
        )
        from test_studio_walkbox_exchange import payload
        before = source()
        file = payload()
        imported = apply_room_walkbox_exchange(before, "Harbor",
                    preview_room_walkbox_exchange(before, "Harbor", file))
        # Deliberately change routing: the old compressed bytes are no longer
        # active so normal persistence omits them until Undo restores the data.
        changed = edit_room(imported, lambda r: replace(r,
                    box_routes=((0, None, None), (None, 1, None), (None, None, 2))))
        history = h.record_walkbox_edit(h.WalkboxHistory(), imported, changed, "Harbor")
        restored, _ = h.undo_walkbox_edit(history, changed, "Harbor")
        self.assertEqual(export_room_walkbox_exchange(restored, "Harbor"), file)


    def test_undo_of_original_boxd_keeps_reserved_record_and_chunk_order(self):
        h = self.module()
        from adventure_studio.studio_walkbox_exchange import (
            apply_room_walkbox_exchange, export_room_walkbox_exchange, preview_room_walkbox_exchange,
        )
        from test_studio_walkbox_native_exchange import extracted
        old = source()
        file = extracted()
        imported = apply_room_walkbox_exchange(old, "Harbor",
                    preview_room_walkbox_exchange(old, "Harbor", file))
        flagged = set_flags(imported, 0x80)
        history = h.record_walkbox_edit(h.WalkboxHistory(), imported, flagged, "Harbor")
        restored, _ = h.undo_walkbox_edit(history, flagged, "Harbor")
        self.assertEqual(export_room_walkbox_exchange(restored, "Harbor"), file)

"""Restoring an earlier walkbox must restore explicit point/flag references."""
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_box_queries import ROOM_BOX_ACTIONS, RoomBoxQueryKind, SampleRoomBoxStep
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step
from adventure_studio.studio_walkbox_history import WalkboxHistory, record_walkbox_edit, redo_walkbox_edit, undo_walkbox_edit
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from adventure_studio.studio_walkbox_predicate_choices import walkbox_condition_choices
from test_walkbox_removal import source


def arrangement():
    raw = source()
    choices = tuple(value for _, value in walkbox_condition_choices(parse_document(raw), "Harbor"))
    action = next(label for label, kind in ROOM_BOX_ACTIONS.items() if kind is RoomBoxQueryKind.CONTAINS)
    raw = append_sequence_step(raw, "Harbor", "Door", "Open", action, choices[2], None,
                               "var:OnEastPath", None, 210, 105)
    return append_sequence_step(raw, "Harbor", "Door", "Open", "Raummeldung anzeigen",
                                None, None, None, None, 120, 45, subtitle="DIE ALTE MELDUNG")


def readings(raw):
    sequence, = parse_document(raw).interaction_sequences
    query = next(step for step in sequence.steps if isinstance(step, SampleRoomBoxStep))
    return query.query.box, sequence.steps[1].text


class WalkboxQueryHistoryTest(unittest.TestCase):
    def test_removal_undo_and_redo_preserve_physical_target_and_unrelated_text(self):
        before = arrangement()
        edited = remove_room_walkbox(before, "Harbor", 2)
        history = record_walkbox_edit(WalkboxHistory(), before, edited, "Harbor")
        self.assertEqual(readings(edited), (2, "DIE ALTE MELDUNG"))
        after_separate_edit = replace_sequence_step(edited, "Harbor|Door|Open", 1, "Raummeldung anzeigen",
                                                   None, None, None, None, 120, 45, subtitle="DIE NEUE MELDUNG")
        undone, history = undo_walkbox_edit(history, after_separate_edit, "Harbor")
        self.assertEqual(readings(undone), (3, "DIE NEUE MELDUNG"))
        redone, _ = redo_walkbox_edit(history, undone, "Harbor")
        self.assertEqual(readings(redone), (2, "DIE NEUE MELDUNG"))

    def test_independently_retargeted_query_refuses_to_guess_during_undo(self):
        before = arrangement()
        edited = remove_room_walkbox(before, "Harbor", 2)
        history = record_walkbox_edit(WalkboxHistory(), before, edited, "Harbor")
        choices = tuple(value for _, value in walkbox_condition_choices(parse_document(edited), "Harbor"))
        action = next(label for label, kind in ROOM_BOX_ACTIONS.items() if kind is RoomBoxQueryKind.CONTAINS)
        changed = replace_sequence_step(edited, "Harbor|Door|Open", 0, action, choices[0], None,
                                        "var:OnEastPath", None, 210, 105)
        with self.assertRaisesRegex(ValueError, "geändert"):
            undo_walkbox_edit(history, changed, "Harbor")

    def test_scummc_emits_restored_box_index_and_generated_room_keeps_geometry(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences

        before = arrangement()
        edited = remove_room_walkbox(before, "Harbor", 2)
        history = record_walkbox_edit(WalkboxHistory(), before, edited, "Harbor")
        restored, _ = undo_walkbox_edit(history, edited, "Harbor")
        self.assertEqual(restored, before)

        def compiler_source(raw):
            document = parse_document(raw)
            room = document.rooms[0]
            return inject_interaction_sequences(
                scummc_room_source(room), room.name, document.interaction_sequences,
                document.actors, document.costumes, room, inventory_rooms=document.rooms,
            )

        self.assertIn("isInBox(210,105,2);", compiler_source(edited))
        self.assertIn("isInBox(210,105,3);", compiler_source(restored))

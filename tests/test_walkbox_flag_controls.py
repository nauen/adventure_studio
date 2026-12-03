"""Switching a box or flag cannot apply the previous form's value."""
import unittest

from adventure_studio.studio_walkbox_flag_controls import read_flag_selection, save_flag_selection
from adventure_studio.studio_walkbox_lifecycle import author_room_walkbox_flag, remove_room_walkbox
from test_walkbox_removal import source


class WalkboxFlagControlsTests(unittest.TestCase):
    def setUp(self):
        self.raw = source()
        self.form = read_flag_selection(self.raw, "Harbor", 2.0, "locked")

    def test_explicit_selected_flag_is_saved(self):
        self.assertFalse(self.form.enabled)
        changed, printed = save_flag_selection(self.raw, "Harbor", 2.0, "locked", True, self.form)
        self.assertTrue(printed.enabled)
        self.assertFalse(read_flag_selection(changed, "Harbor", 1, "locked").enabled)
        self.assertFalse(read_flag_selection(changed, "Harbor", 2, "invisible").enabled)

    def test_old_room_box_or_bit_cannot_be_applied(self):
        for room, index, key in (("Cellar", 2, "locked"), ("Harbor", 3, "locked"),
                                 ("Harbor", 2, "invisible")):
            with self.subTest(room=room, index=index, key=key), self.assertRaisesRegex(ValueError, "abwarten"):
                save_flag_selection(self.raw, room, index, key, True, self.form)

    def test_same_index_cannot_be_reused_after_delete_or_independent_edit(self):
        cases = (remove_room_walkbox(self.raw, "Harbor", 2),
                 author_room_walkbox_flag(self.raw, "Harbor", 2, "invisible", True))
        for changed in cases:
            with self.assertRaisesRegex(ValueError, "abwarten"):
                save_flag_selection(changed, "Harbor", 2, "locked", True, self.form)

    def test_draft_or_blank_selection_is_not_editable(self):
        for index in (None, float("nan"), 1.5, 0, 5, True):
            with self.subTest(index=index):
                self.assertIsNone(read_flag_selection(self.raw, "Harbor", index, "locked"))

"""One Studio timeline reorder can be undone without reverting unrelated edits."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.studio_cutscene_edit import move_cutscene_step, undo_cutscene_move
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, sequence_choices, sequence_steps
from examples.build_station import EXAMPLE, author_project


class CutsceneEditTests(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.selection, = (value for _, value in sequence_choices(cls.raw)
                          if value.startswith("Airlock|EvacuationPanel|Push"))

    def test_move_and_undo_preserve_a_separately_edited_interaction(self):
        before = sequence_steps(self.raw, self.selection)
        staged, selected, command = move_cutscene_step(self.raw, self.selection, 4, "Nach unten")
        self.assertEqual(selected, 5)
        self.assertEqual(sequence_steps(staged, self.selection)[4:6], (before[5], before[4]))
        other = append_sequence_step(staged, "Service", "StatusPanel", "Close", "Warten",
                                     None, None, None, 1)
        restored, selected = undo_cutscene_move(other, self.selection, command)
        equivalent = append_sequence_step(self.raw, "Service", "StatusPanel", "Close", "Warten",
                                          None, None, None, 1)
        self.assertEqual(restored, equivalent)
        self.assertEqual(selected, 4)

    def test_undo_refuses_another_selection_and_a_new_edit_to_the_same_action(self):
        staged, _, command = move_cutscene_step(self.raw, self.selection, 4, "Nach unten")
        with self.assertRaisesRegex(ValueError, "diese Szene"):
            undo_cutscene_move(staged, "Service|StatusPanel|Close", command)
        changed = replace_sequence_step(staged, self.selection, 5, "Warten", None, None, None, 2)
        with self.assertRaisesRegex(ValueError, "inzwischen geändert"):
            undo_cutscene_move(changed, self.selection, command)

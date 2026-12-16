"""Normal authored list-range shuffle emits native v6 code without replaying it on Escape."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, remove_state_list, save_state_list, sequence_steps, set_sequence_skippable,
)


class StateListShuffleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw, cls.list_id = save_state_list(raw, None, "Archivcodes", [101, 2, 7, 9, -103])

    def authored(self, first, last, key=None):
        return append_sequence_step(self.raw, "Office", "Photo", "Pull", "Werteliste mischen",
                                    None, None, key or self.list_id, first, last)

    def test_roundtrip_compiler_range_and_single_escape_commit(self):
        raw = self.authored(2, 4)
        raw = append_sequence_step(raw, "Office", "Photo", "Pull", "Warten",
                                   None, None, None, 2)
        raw = set_sequence_skippable(raw, "Office|Photo|Pull", True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertIn("Archivcodes: Plätze 2 bis 4 mischen", sequence_steps(reopened, "Office|Photo|Pull"))
        doc = parse_document(reopened)
        room = next(x for x in doc.rooms if x.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, room, doc.sound_assets,
                                              inventory_rooms=doc.rooms)
        statement = "shuffle(ASStateList_List1,1,3);"
        self.assertEqual(source.count(statement), 2)
        self.assertRegex(source, r"shuffle\(ASStateList_List1,1,3\);\s+ASCommittedSteps = 1;")
        self.assertRegex(source, r"if \(ASCommittedSteps < 1\) \{\s+shuffle\(ASStateList_List1,1,3\);")
        with self.assertRaisesRegex(ValueError, "Werteliste"):
            remove_state_list(reopened, self.list_id)
        with self.assertRaisesRegex(ValueError, "Listenpl|Plätze"):
            save_state_list(reopened, self.list_id, "Archivcodes", [101, 2])

    def test_invalid_or_reversed_intervals_fail_before_export(self):
        for first, last in ((0, 4), (4, 2), (2, 6), (1.5, 4)):
            with self.subTest(first=first, last=last), self.assertRaisesRegex(ValueError, "Listenpl|Plätze"):
                self.authored(first, last)
        with self.assertRaisesRegex(ValueError, "Werteliste"):
            self.authored(2, 4, "Missing")

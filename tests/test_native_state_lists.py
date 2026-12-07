"""A named state list keeps its slots separate across the native project."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition, set_sequence_skippable


CELL = "cell:ArchiveCodes:2"
ID = "Office|Photo|LookAt"


class NativeStateListsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def with_list(self):
        raw = json.loads(self.original)
        raw["state_lists"] = [{"id": "ArchiveCodes", "label": "Archivcodes", "values": [2, 0, -3]}]
        return json.dumps(raw)

    def test_existing_project_can_set_and_compare_one_named_slot(self):
        raw = self.with_list()
        raw = append_sequence_step(raw, "Office", "Photo", "Pull", "Spielvariable setzen",
                                   None, None, "var:" + CELL, 7)
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 100, 54, subtitle="CODE SECOND SLOT")
        raw = set_sequence_condition(raw, ID, "var:" + CELL, 7)
        story, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        document = parse_document(reopened)
        self.assertEqual(document.state_lists[0].values, (2, 0, -3))
        self.assertEqual(json.loads(reopened)["state_lists"][0]["label"], "Archivcodes")
        office = next(room for room in document.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(office), office.name, document.interaction_sequences,
                                              document.actors, document.costumes, office, document.sound_assets,
                                              inventory_rooms=document.rooms)
        self.assertIn("ASStateList_ArchiveCodes[1] = 7;", source)
        self.assertIn("ASStateList_ArchiveCodes[1] == 7", source)
        self.assertNotIn("ASStateList_ArchiveCodes[0] =", source)
        self.assertNotIn("ASStateList_ArchiveCodes[2] =", source)

    def test_real_native_index_and_old_project_are_preserved(self):
        from adventure_studio.scumm_state_lists import inject_state_lists

        raw = self.with_list()
        doc = parse_document(raw)
        bootstrap = "script main (int bootParam) {\n        startRoom(Office);\n}\n"
        source, header = inject_state_lists(bootstrap, "", "Office", doc.state_lists)
        self.assertIn("int* ASStateList_ArchiveCodes;", header)
        self.assertLess(source.index("dimInt(ASStateList_ArchiveCodes,2);"), source.index("startRoom(Office);"))
        for index, value in enumerate((2, 0, -3)):
            self.assertIn(f"ASStateList_ArchiveCodes[{index}] = {value};", source)
        self.assertEqual(inject_state_lists(bootstrap, "", "Office", ()), (bootstrap, ""))
        for cell in ("cell:Missing:1", "cell:ArchiveCodes:0", "cell:ArchiveCodes:4", "cell:ArchiveCodes:01"):
            with self.subTest(cell=cell), self.assertRaisesRegex(ValueError, "Werteliste|Listenplatz"):
                append_sequence_step(raw, "Office", "Photo", "Pull", "Spielvariable setzen",
                                     None, None, "var:" + cell, 7)
        self.assertNotIn("state_lists", json.loads(canonical_studio_project(self.story, self.original))["native"])

    def test_list_identifiers_do_not_collide_with_longer_identifiers(self):
        from adventure_studio.scumm_state_lists import StateList, inject_state_lists

        # The normal editor reuses the first free ID after a removal;
        # List1 can therefore be emitted after existing List10.
        lists = (StateList("List10", "Switches", (3,)), StateList("List1", "Clues", (5,)))
        boot = "script main (int bootParam) {\n        startRoom(Office);\n}\n"
        source, header = inject_state_lists(boot, "", "Office", lists)
        self.assertIn("ASStateList_List10[0] = 3;", source)
        self.assertIn("ASStateList_List1[0] = 5;", source)
        self.assertIn("int* ASStateList_List10;", header)
        self.assertIn("int* ASStateList_List1;", header)
        with self.assertRaisesRegex(ValueError, "kollidiert"):
            inject_state_lists(boot, "int ASStateList_List1;", "Office", lists)

    def test_relative_list_change_declares_escape_snapshot_before_verb_cases(self):
        raw = append_sequence_step(self.with_list(), "Office", "Photo", "Pull", "Spielvariable ändern",
                                   None, None, "var:" + CELL, 1)
        raw = set_sequence_skippable(raw, "Office|Photo|Pull", True)
        doc = parse_document(raw)
        office = next(room for room in doc.rooms if room.name == "Office")
        source = inject_interaction_sequences(scummc_room_source(office), office.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, office, doc.sound_assets,
                                              inventory_rooms=doc.rooms)
        snapshot = "ASBeforeList_ArchiveCodes_1"
        self.assertRegex(source, rf"verb\([^)]*\)\s*\{{\s+int {snapshot};\s+case Pull:")
        self.assertIn(f"{snapshot} = ASStateList_ArchiveCodes[1];", source)
        self.assertIn(f"ASStateList_ArchiveCodes[1] = {snapshot};", source)

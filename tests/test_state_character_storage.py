"""The normal puzzle-state model can opt into native character-width storage."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.scumm_state_grid import StateGrid, inject_state_grids
from adventure_studio.scumm_state_lists import StateList, inject_state_lists
from adventure_studio.studio_sequences import save_state_grid, save_state_list


class StateCharacterStorageTest(TestCase):
    def test_existing_array_contract_is_unchanged(self):
        raw = canonical_json(GameDocument("States", (scrolling_fixture(), destination_fixture())))
        raw, _ = save_state_list(raw, None, "Werte", [-3])
        raw, _ = save_state_grid(raw, None, "Tabelle", [[-32768, 32767]])
        doc = parse_document(raw)
        self.assertNotIn("byte_storage", raw)
        self.assertEqual(raw, canonical_json(doc))
        marker = "        startRoom(Harbor);\n"
        self.assertIn("dimInt(ASStateList_List1,0);", inject_state_lists(marker, "", "Harbor", doc.state_lists)[0])
        self.assertIn("dimInt2(ASStateGrid_Grid1,0,1);", inject_state_grids(marker, "", "Harbor", doc.state_grids)[0])

    def test_explicit_format_persists_both_shapes_and_full_byte_boundaries(self):
        raw = canonical_json(GameDocument("States", (scrolling_fixture(), destination_fixture())))
        raw, _ = save_state_list(raw, None, "Zeichencodes", [0, 255], byte_storage=True)
        raw, _ = save_state_grid(raw, None, "Codefeld", [[0, 255], [81, 0]], byte_storage=True)
        doc = parse_document(raw)
        self.assertEqual(raw.count('"byte_storage":true') + raw.count('"byte_storage": true'), 2)
        self.assertEqual(raw, canonical_json(doc))
        marker = "        startRoom(Harbor);\n"
        src, header = inject_state_lists(marker, "", "Harbor", doc.state_lists)
        src, header = inject_state_grids(src, header, "Harbor", doc.state_grids)
        for command in ("dimChar(ASStateList_List1,1);", "ASStateList_List1[1] = 255;",
                        "dimChar2(ASStateGrid_Grid1,1,1);", "ASStateGrid_Grid1[0,1] = 255;",
                        "ASStateGrid_Grid1[1,0] = 81;"):
            self.assertIn(command, src)
        self.assertIn("int* ASStateGrid_Grid1;", header)

    def test_invalid_start_values_are_not_silently_truncated(self):
        for value in (-1, 256, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                StateList("Code", "Code", (value,), True)
            with self.subTest(value=value), self.assertRaises(ValueError):
                StateGrid("Code", "Code", ((value,),), True)
        with self.assertRaises(ValueError):
            StateList("Code", "Code", (1,), "byte")

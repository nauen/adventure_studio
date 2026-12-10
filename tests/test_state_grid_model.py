from unittest import TestCase

from adventure_studio.scumm_state_grid import StateGrid, state_grid_cell


class StateGridModelTest(TestCase):
    def test_native_allocation_and_unambiguous_rectangular_cell_order(self):
        grid = StateGrid("Board", "Schaltbrett", ((0, 0, 17), (-3, 0, 0)))
        self.assertEqual(grid.scummc(), (
            "dimInt2(ASStateGrid_Board,1,2);",
            "ASStateGrid_Board[0,2] = 17;",
            "ASStateGrid_Board[1,0] = -3;",
        ))

    def test_coordinate_is_stable_when_adding_a_column(self):
        self.assertEqual(state_grid_cell("grid:Board:2:1"), ("Board", 1, 0))
        self.assertIsNone(state_grid_cell("cell:Board:2"))
        for bad in ("grid:Board:0:1", "grid:Board:1:32769", "grid:Board::1", "grid:Board:1:1;"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                state_grid_cell(bad)

    def test_validation_does_not_conflate_words_and_text(self):
        for values in ((), ((0,), (0, 1)), ((65535,),), ((True,),), (("A",),)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                StateGrid("Board", "Brett", values)

    def test_edit_in_normal_model_and_reopen_uses_native_cell_references(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import game_variable_names, parse_document
        from adventure_studio.scumm_state_grid import inject_state_grids
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, save_state_grid, set_sequence_condition
        from station_live_state_notice_scenario import PANEL, ROOM, seed

        story, raw = seed()
        raw, key = save_state_grid(raw, None, "Schaltbrett", [[0, 0, 17], [-3, 0, 0]])
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen",
                                   None, None, f"var:grid:{key}:1:3", 9)
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Wert übernehmen",
                                   f"var:grid:{key}:2:1", None, "var:GridReadback", None)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", f"var:grid:{key}:1:3", 9)
        raw, _ = save_state_grid(raw, key, "Schaltbrett", [[0, 0, 17, 0], [-3, 0, 0, 0]])
        with self.assertRaisesRegex(ValueError, "Tabellenzelle"):
            save_state_grid(raw, key, "Schaltbrett", [[0, 0, 17, 0]])
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertIn("GridReadback", game_variable_names(doc))
        self.assertTrue(all(not name.startswith("grid:") for name in game_variable_names(doc)))
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"ASStateGrid_{key}[0,2] = 9;", emitted)
        self.assertIn(f"ASGameVar_GridReadback = ASStateGrid_{key}[1,0];", emitted)
        self.assertIn(f"if(ASStateGrid_{key}[0,2] != 9) return;", emitted)
        bootstrap, header = inject_state_grids("        startRoom(Control);\n", "", "Control", doc.state_grids)
        self.assertIn(f"dimInt2(ASStateGrid_{key},1,3);", bootstrap)
        self.assertIn(f"int* ASStateGrid_{key};", header)

    def test_skip_snapshot_is_declared_before_every_verb_case(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_sequences import append_sequence_step, save_state_grid, set_sequence_skippable
        from station_live_state_notice_scenario import PANEL, ROOM, seed

        _, raw = seed()
        raw, key = save_state_grid(raw, None, "Schaltbrett", [[3, 5], [7, 11]])
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable ändern",
                                   None, None, f"var:grid:{key}:1:2", -2)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PANEL}|Pull", True)
        doc = parse_document(raw)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        panel = emitted.split(f"    object {PANEL} {{", 1)[1]
        local = f"ASBeforeGrid_{key}_0_1"
        assert panel.count(f"int {local};") == 1
        self.assertLess(panel.index(f"int {local};"), panel.index("case "))
        self.assertIn(f"{local} = ASStateGrid_{key}[0,1];", panel)
        self.assertIn(f"ASStateGrid_{key}[0,1] = {local};", panel)

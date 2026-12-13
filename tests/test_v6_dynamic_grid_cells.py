"""Contract: choose the actual row and column of a named puzzle table."""
import re
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_grid, set_sequence_condition
from station_live_state_notice_scenario import PANEL, ROOM, seed


class DynamicGridCellTest(TestCase):
    @staticmethod
    def board():
        story, raw = seed()
        raw, key = save_state_grid(raw, None, "Schaltbrett", [[3, 5, 17], [-3, 7, 11]])
        for name, value in (("BoardRow", 2), ("BoardColumn", 3)):
            raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen",
                                       None, None, "var:" + name, value)
        return story, raw, key

    @staticmethod
    def source(story, raw):
        _, restored = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(restored)
        room = next(item for item in doc.rooms if item.name == ROOM)
        src = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                           doc.actors, doc.costumes, room, inventory_rooms=doc.rooms,
                                           state_grids=doc.state_grids)
        return src, doc

    def test_write_addresses_both_axes_and_checks_both_ranges_first(self):
        story, raw, key = self.board()
        target = f"var:gridvar:{key}:BoardRow:BoardColumn"
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen", None, None, target, 513)
        emitted, doc = self.source(story, raw)
        row, col = "ASGameVar_BoardRow", "ASGameVar_BoardColumn"
        self.assertIn(f"{row} <= 2", emitted)
        self.assertIn(f"{col} <= 3", emitted)
        self.assertIn(f"{row} >= 1", emitted)
        self.assertIn(f"{col} >= 1", emitted)
        self.assertRegex(emitted, rf"if\s*\([^{{]*\)\s*{{\s*ASStateGrid_{key}\[{row}\s*-\s*1,\s*{col}\s*-\s*1\]\s*=\s*513;")
        self.assertNotIn(target[4:], game_variable_names(doc))

    def test_mixed_axis_and_invalid_negative_comparison_use_safe_native_branch(self):
        story, raw, key = self.board()
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Wert übernehmen",
                                   f"var:gridvar:{key}:BoardRow:3", None, "var:BoardRead", None)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close",
                                     f"var:gridvar:{key}:2:BoardColumn", 513, "!=")
        emitted, _ = self.source(story, raw)
        axis = "ASGameVar_BoardColumn"
        # ScummC evaluates both sides of &&, so the array read itself must be
        # inside a ternary's valid arm, not on the right of a binary AND.
        guard = rf"\?\s*\(?ASStateGrid_{key}\[1,\s*{axis}\s*-\s*1\]\s*!=\s*513\)?\s*:\s*0"
        self.assertRegex(emitted, re.compile(guard))
        self.assertRegex(emitted, rf"ASGameVar_BoardRead\s*=\s*ASStateGrid_{key}\[ASGameVar_BoardRow\s*-\s*1,\s*2\]")

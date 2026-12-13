"""Only values restored from entry state need native snapshot slots."""
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable


class RelativeValueSnapshotBudgetTest(TestCase):
    def test_initialized_relative_values_do_not_exhaust_native_snapshot_slots(self):
        raw = canonical_json(GameDocument("Repair", (scrolling_fixture(), destination_fixture())))
        for i in range(12):
            for kind, value in (("Spielvariable setzen", i), ("Spielvariable ändern", -1)):
                raw = append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                           None, None, f"var:Relay{i}", value)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Spielvariable ändern",
                                   None, None, "var:PersistentCount", 3)
        raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        area = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(area), area.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes, area)
        self.assertNotIn("ASBefore_Relay", source)
        self.assertEqual(source.count("int ASBefore_PersistentCount;"), 1)
        _, override = source.split("} override {", 1)
        for i in range(12):
            self.assertIn(f"ASGameVar_Relay{i} = {i};", override)
            self.assertIn(f"ASGameVar_Relay{i} = ASGameVar_Relay{i} + (-1);", override)
        self.assertIn("ASGameVar_PersistentCount = ASBefore_PersistentCount;", override)
        self.assertIn("ASGameVar_PersistentCount = ASGameVar_PersistentCount + (3);", override)

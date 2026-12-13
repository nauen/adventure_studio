"""Contract: reuse ordinary condition rows in independent puzzle groups."""
import json
from unittest import TestCase

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import set_sequence_condition
import test_interaction_live_branch as fixture


class InteractionConditionGroupTest(TestCase):
    @staticmethod
    def saved_rows():
        data, _ = fixture.InteractionLiveBranchTest.candidate()
        return set_sequence_condition(
            json.dumps(data), "Service|StatusPanel|Pull",
            "var:ConsoleReady", 1, "==", "var:ConsoleResult", 1, "==", "or",
            additional_conditions=(("and", "var:ConsoleFinished", "==", 1),),
        )

    def test_existing_left_fold_has_unchanged_source(self):
        src = fixture.InteractionLiveBranchTest.emit(parse_document(self.saved_rows()))
        self.assertIn(
            "((ASGameVar_ConsoleReady == 1) || (ASGameVar_ConsoleResult == 1)) && (ASGameVar_ConsoleFinished == 1)",
            src,
        )

    def test_two_rows_can_form_an_independent_alternative(self):
        raw = json.loads(self.saved_rows())
        sequence = next(row for row in raw["interaction_sequences"]
                        if (row["room"], row["hotspot_id"], row["verb"]) == ("Service", "StatusPanel", "Pull"))
        sequence["condition_groups"] = [[1, 2]]
        restored = parse_document(json.dumps(raw))
        self.assertEqual(parse_document(canonical_json(restored)), restored)
        src = fixture.InteractionLiveBranchTest.emit(restored)
        self.assertIn(
            "(ASGameVar_ConsoleReady == 1) || ((ASGameVar_ConsoleResult == 1) && (ASGameVar_ConsoleFinished == 1))",
            src,
        )

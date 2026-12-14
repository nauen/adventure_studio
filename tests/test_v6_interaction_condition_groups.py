"""Contract: reuse ordinary condition rows in independent puzzle groups."""
import json
from unittest import TestCase

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import duplicate_sequence_variant, sequence_choices, set_sequence_condition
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

    def test_overlap_validation_uses_same_grouping_as_export(self):
        raw = self.saved_rows()
        identity = next(key for _, key in sequence_choices(raw) if key.startswith("Service|StatusPanel|Pull|"))
        grouped = set_sequence_condition(raw, identity, "var:ConsoleReady", 1, "==",
                                         "var:ConsoleResult", 1, "==", "or",
                                         additional_conditions=(("and", "var:ConsoleFinished", "==", 1),),
                                         condition_groups=((1, 2),))
        identity = next(key for _, key in sequence_choices(grouped) if "|group:" in key)
        # A OR (B AND C) is disjoint from !A AND (!B OR !C).
        opposite = duplicate_sequence_variant(grouped, identity, "var:ConsoleReady", 1, "!=",
                                             "var:ConsoleResult", 1, "!=", "and",
                                             additional_conditions=(("or", "var:ConsoleFinished", "!=", 1),),
                                             condition_groups=((1, 2),))
        self.assertEqual(len([s for s in parse_document(opposite).interaction_sequences
                              if (s.room, s.hotspot_id, s.verb) == ("Service", "StatusPanel", "Pull")]), 2)
        with self.assertRaisesRegex(ValueError, "overlapping conditions"):
            duplicate_sequence_variant(grouped, identity, "var:ConsoleReady", 1,
                                       additional_conditions=(), condition_groups=())

    def test_crossed_groups_reject_and_nested_groups_fold(self):
        from adventure_studio.scumm_condition_groups import condition_group_spans, fold_condition_rows
        for invalid in (((0, 2), (1, 3)), ((0, 1), (1, 2)), ((0, 0),), ((1, 4),), ((False, 1),)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                condition_group_spans(invalid, 4)
        combine = lambda join, left, right: f"({left} {join} {right})"
        rows = (("or", "B"), ("and", "C"), ("or", "D"))
        groups = condition_group_spans(((2, 3), (1, 3)), 4)
        self.assertEqual(fold_condition_rows("A", rows, groups, combine), "(A or (B and (C or D)))")

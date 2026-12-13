"""Model and compiler-source contract for native Boolean puzzle flags."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import (
    GameDocument, InteractionSequence, SetGameVariableStep, canonical_json,
    game_variable_names, parse_document, puzzle_flag_names,
)


class PuzzleFlagTests(unittest.TestCase):
    def setUp(self):
        self.room = scrolling_fixture()
        self.start = InteractionSequence("Harbor", "Key", "Close", (
            SetGameVariableStep("flag:Gate", 1), SetGameVariableStep("Gate", 37),
        ))
        self.observe = InteractionSequence("Harbor", "Key", "Push", (
            SetGameVariableStep("flag:Gate", 0),), condition_variable="flag:Gate",
            condition_state=1, condition_second_target="var:Gate", condition_second_value=37)
        self.document = GameDocument("PuzzleFlag", (self.room, destination_fixture()),
                                     interaction_sequences=(self.start, self.observe))

    def test_round_trip_separates_flag_and_word_with_same_name(self):
        restored = parse_document(canonical_json(self.document))
        self.assertEqual(restored, self.document)
        self.assertEqual(puzzle_flag_names(restored), ("flag:Gate",))
        self.assertEqual(game_variable_names(restored), ("Gate",))

    def test_compiler_source_writes_and_compares_independent_symbols(self):
        doc = parse_document(canonical_json(self.document))
        rendered = inject_interaction_sequences(scummc_room_source(self.room), self.room.name,
                                                doc.interaction_sequences, (), (), self.room)
        self.assertIn("ASGameFlag_Gate = 1;", rendered)
        self.assertIn("ASGameFlag_Gate = 0;", rendered)
        self.assertIn("ASGameVar_Gate = 37;", rendered)
        self.assertIn("ASGameFlag_Gate == 1", rendered)
        self.assertIn("ASGameVar_Gate == 37", rendered)

    def test_invalid_flag_writes_and_word_copy_are_rejected(self):
        variants = (SetGameVariableStep("flag:Gate", 2),
                    SetGameVariableStep("flag:Gate", 1, relative=True),
                    SetGameVariableStep("flag:Gate", 0, random_upper=1),
                    SetGameVariableStep("flag:Gate", "Gate"),
                    SetGameVariableStep("Gate", "flag:Gate"))
        for step in variants:
            with self.subTest(step=step), self.assertRaises(ValueError):
                parse_document(canonical_json(replace(
                    self.document, interaction_sequences=(replace(self.start, steps=(step,)),))))

    def test_flag_can_be_a_second_condition_but_only_with_boolean_state(self):
        compare = replace(self.observe, condition_variable="Gate", condition_state=37,
                          condition_second_target="var:flag:Gate", condition_second_value=0)
        doc = replace(self.document, interaction_sequences=(self.start, compare))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        for edited in (replace(compare, condition_second_value=2),
                       replace(compare, condition_second_operator="<"),
                       replace(self.observe, condition_operator="!=")):
            with self.subTest(sequence=edited), self.assertRaises(ValueError):
                parse_document(canonical_json(replace(doc, interaction_sequences=(self.start, edited))))

"""Model and compiler-source contract for native Boolean puzzle flags."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import (
    GameDocument, InteractionSequence, SetGameVariableStep, canonical_json,
    game_variable_names, parse_document, puzzle_flag_names, puzzle_flag_form_choices,
    puzzle_flag_form_target, puzzle_flag_form_value, puzzle_flag_label, puzzle_flag_reference, puzzle_flag_symbol,
)


from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, save_room_cue, sequence_choices, set_sequence_condition,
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

    def test_normal_action_and_cue_form_do_not_require_internal_ids(self):
        raw = canonical_json(GameDocument("FormFlags", (self.room, destination_fixture())))
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Spielmarke setzen",
                                   None, None, "Gate", None)
        raw, cue = save_room_cue(raw, "Harbor", None, "Reset", scope="game")
        raw = edit_room_cue_action(raw, "Harbor", cue, "steps", "append",
                                   kind="Spielmarke zurücksetzen", target_id="Gate")
        raw = append_sequence_step(raw, "Harbor", "Key", "Push", "Warten",
                                   None, None, None, 1)
        doc = parse_document(raw)
        form = dict(puzzle_flag_form_choices(doc))["Gate: nicht gesetzt"]
        target, bit = puzzle_flag_form_value(form)
        raw = set_sequence_condition(raw, "Harbor|Key|Push", target, bit)
        doc = parse_document(raw)
        self.assertEqual(doc.room_cues[0].steps, (SetGameVariableStep("flag:Gate", 0),))
        self.assertEqual(doc.interaction_sequences[0].steps, (SetGameVariableStep("flag:Gate", 1),))
        self.assertEqual(puzzle_flag_form_target(target, doc.interaction_sequences[1].condition_state), form)
        self.assertIn("Spielmarke Gate nicht gesetzt", sequence_choices(raw)[1][0])

    def test_natural_label_round_trips_without_compiler_syntax(self):
        label = "Siegel geprüft | Fach 2: bereit"
        ref = puzzle_flag_reference(label)
        self.assertNotIn("|", ref)
        self.assertEqual(puzzle_flag_label(ref), label)
        self.assertEqual(ref, puzzle_flag_reference("Siegel geprüft | Fach 2: bereit"))
        self.assertRegex(puzzle_flag_symbol(ref), r"^ASGameFlag_U_[0-9a-f]{32}$")
        raw = canonical_json(GameDocument("NamedFlags", (self.room, destination_fixture())))
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Spielmarke setzen",
                                   None, None, label, None)
        doc = parse_document(raw)
        self.assertEqual(doc.interaction_sequences[0].steps, (SetGameVariableStep(ref, 1),))
        self.assertIn(label + ": gesetzt", dict(puzzle_flag_form_choices(doc)))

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

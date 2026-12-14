import unittest

from adventure_studio.scumm_value_calculation import CalculateGameValueStep


class GameValueCalculationTests(unittest.TestCase):
    def setUp(self):
        self.expression = {"Result": "R", "Source": "S", "Cell": "A[I - 1]"}.__getitem__
        self.bounds = {"Cell": "I >= 1 && I <= 5"}.get

    def test_four_calculations_preserve_operand_order(self):
        for op in ("+", "-", "*", "/"):
            with self.subTest(op=op):
                step = CalculateGameValueStep("Result", -7, op, "var:Source")
                expected = f"R = -7 {op} S;"
                if op == "/":
                    expected = f"if (S != 0) {{ {expected} }}"
                self.assertEqual(step.scummc(self.expression, self.bounds), expected)

    def test_bounds_checked_before_reading_dynamic_divisor_or_target(self):
        step = CalculateGameValueStep("Cell", "var:Source", "/", "var:Cell")
        self.assertEqual(
            step.scummc(self.expression, self.bounds),
            "if (I >= 1 && I <= 5) { if (A[I - 1] != 0) { A[I - 1] = S / A[I - 1]; } }",
        )

    def test_known_zero_and_unsupported_or_nonnumeric_values_are_rejected(self):
        for left, op, right in ((2, "/", 0), (1, "%", 2), (True, "+", 1), (1, "+", 32768),
                                ("Source", "-", 1), ("var:", "+", 1)):
            with self.subTest(left=left, op=op, right=right):
                with self.assertRaises(ValueError):
                    CalculateGameValueStep("Result", left, op, right)


class SavedGameValueCalculationTests(unittest.TestCase):
    def test_roundtrip_compiles_one_calculation_in_a_game_cue_and_replays_pending_interaction(self):
        from dataclasses import replace
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from examples.build_professor import EXAMPLE, author_project
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import (
            InteractionSequence, RoomCue, SetGameVariableStep, canonical_json,
            game_variable_names, parse_document,
        )
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import save_state_list

        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, key = save_state_list(raw, None, "Archivfächer", [3, 11, -7, 45])
        doc = parse_document(raw)
        init = SetGameVariableStep("Fach", 1)
        calc = CalculateGameValueStep("Gemerkt", -7, "/", f"var:cellvar:{key}:Fach")
        cue_calc = CalculateGameValueStep("Faktor", "var:Gemerkt", "*", 10)
        seq = InteractionSequence("Office", "Photo", "Pull", (init, calc), skippable=True)
        changed = replace(doc, interaction_sequences=(*doc.interaction_sequences, seq),
                          room_cues=(*doc.room_cues, RoomCue("Office", "Math", "Rechnen", (cue_calc,), scope="game")))
        saved_story, raw = parse_studio_project(canonical_studio_project(story, canonical_json(changed)))
        reopened = parse_document(raw)
        self.assertEqual(story, saved_story)
        self.assertEqual(reopened.interaction_sequences[-1].steps, (init, calc))
        self.assertEqual(reopened.room_cues[-1].steps, (cue_calc,))
        self.assertTrue({"Faktor", "Gemerkt", "Fach"} <= set(game_variable_names(reopened)))
        room = next(item for item in reopened.rooms if item.name == "Office")
        source = inject_interaction_sequences(
            scummc_room_source(room), room.name, reopened.interaction_sequences, reopened.actors,
            reopened.costumes, room, reopened.sound_assets, room_cues=reopened.room_cues,
            inventory_rooms=reopened.rooms, state_lists=reopened.state_lists)
        index = "ASGameVar_Fach"
        divisor = f"ASStateList_{key}[{index} - 1]"
        command = f"ASGameVar_Gemerkt = -7 / {divisor};"
        self.assertEqual(source.count(f"if ({index} >= 1 && {index} <= 4) {{ if ({divisor} != 0) {{ {command} }} }}"), 2)
        self.assertIn("ASGameVar_Faktor = ASGameVar_Gemerkt * 10;", source)
        self.assertIn("if (ASCommittedSteps < 2)", source)
        with self.assertRaisesRegex(ValueError, "vorhandene Werteliste"):
            canonical_json(replace(changed, state_lists=()))


class CalculationEditorTests(unittest.TestCase):
    def test_normal_edit_services_accept_numbers_and_restore_operand_order(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from check_v6_game_value_calculation import CUE, PANEL, ROOM, seed
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.scumm_value_calculation import CALCULATE_GAME_VALUE_KIND
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_sequences import (
            append_sequence_step, edit_room_cue_action, sequence_step_fields,
        )
        with TemporaryDirectory() as work:
            path = Path(work) / "seed.json"
            seed(path)
            _, raw = parse_studio_project(path.read_text())
        cue = next(c for c in parse_document(raw).room_cues if c.label == CUE)
        raw = edit_room_cue_action(raw, ROOM, cue.id, "steps", "append",
                                   kind=CALCULATE_GAME_VALUE_KIND, target_id="var:Produkt",
                                   source="-7", comparison="*", calculation_right="var:Divisor")
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", CALCULATE_GAME_VALUE_KIND,
                                   "var:Divisor", "-7", "var:Quotient", None, subtitle="/")
        doc = parse_document(raw)
        actual = next(c for c in doc.room_cues if c.id == cue.id)
        self.assertEqual(actual.steps, (CalculateGameValueStep("Produkt", -7, "*", "var:Divisor"),))
        seq = next(s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        fields = sequence_step_fields(raw, f"{ROOM}|{PANEL}|Close", len(seq.steps) - 1)
        self.assertEqual(fields, (CALCULATE_GAME_VALUE_KIND, "var:Divisor", "-7", "var:Quotient",
                                  None, None, None, "S", "/"))

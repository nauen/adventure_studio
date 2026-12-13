from unittest import TestCase

from adventure_studio.scumm_named_calculation import NamedCalculation, install_named_calculations


class NamedCalculationTest(TestCase):
    def test_visual_editor_preserves_its_formula_and_rejects_unrepresentable_shapes(self):
        from adventure_studio.studio_named_calculation_controls import formula_fields

        visual = NamedCalculation("Signal", "Signal", ("A",), ("+", ("*", "A", 2), 1))
        self.assertEqual(formula_fields(visual), ("Signal", "A", "*", 2, 1))
        reverse = NamedCalculation("Signal", "Signal", ("A",), ("-", 2, "A"))
        self.assertIsNone(formula_fields(reverse))
        multiple = NamedCalculation("Signal", "Signal", ("A", "B"), ("+", "A", "B"))
        self.assertIsNone(formula_fields(multiple))

    def test_handles_all_native_parameter_slots_without_using_a_hidden_local(self):
        names = tuple(f"Eingabe {n}" for n in range(16))
        formula = NamedCalculation("Signal", "Signalstärke", names, ("+", names[0], names[-1]))
        code = formula.scummc()
        self.assertIn("int ASCalculationInput15)", code)
        self.assertEqual(code.count("int ASCalculationInput"), 16)
        self.assertIn("VAR_RETURN = (ASCalculationInput0 + ASCalculationInput15);", code)
        with self.assertRaisesRegex(ValueError, "16 Eingaben"):
            NamedCalculation("Signal", "Signalstärke", names + ("Weitere",), 0)

    def test_all_paths_publish_result_and_check_nested_divisors_in_safe_order(self):
        formula = NamedCalculation("Signal", "Signalstärke", ("A", "B", "C"),
                                   ("/", "A", ("/", "B", "C")), -5)
        code = formula.scummc()
        self.assertLess(code.index("if (ASCalculationInput2 == 0)"),
                        code.index("if ((ASCalculationInput1 / ASCalculationInput2) == 0)"))
        self.assertEqual(code.count("VAR_RETURN = -5; return;"), 2)
        self.assertIn("VAR_RETURN = (ASCalculationInput0 / (ASCalculationInput1 / ASCalculationInput2));", code)
        with self.assertRaisesRegex(ValueError, "Teiler null"):
            NamedCalculation("Signal", "Signal", ("A",), ("/", 3, "A"))
        with self.assertRaisesRegex(ValueError, "feste Teiler"):
            NamedCalculation("Signal", "Signal", (), ("/", 3, 0), -5)

    def test_validates_author_labels_and_never_uses_them_as_source_code(self):
        formula = NamedCalculation("Signal", "   Wärme  ", ("Überdruck",), ("*", "Überdruck", 2))
        self.assertEqual(formula.label, "Wärme")
        self.assertNotIn("Überdruck", formula.scummc())
        for expression in (True, "runScript()", ("&&", 1, 0), 32768):
            with self.assertRaises(ValueError):
                NamedCalculation("Signal", "Prüfung", (), expression)
        with self.assertRaisesRegex(ValueError, "unterschiedliche Namen"):
            NamedCalculation("Signal", "Prüfung", ("Messwert", "MESSWERT"), 0)

    def test_install_is_opt_in_and_keeps_stable_native_names(self):
        bootstrap = "room ResRoom {\n    script main() {}\n}\n"
        self.assertEqual(install_named_calculations(bootstrap, "header", ()), (bootstrap, "header"))
        item = NamedCalculation("Signal", "Wärme", (), 42)
        source, header = install_named_calculations(bootstrap, "header", (item,))
        self.assertIn("script ResRoom::ASCalculation_Signal;", header)
        self.assertLess(source.index("ASCalculation_Signal"), source.index("script main"))
        with self.assertRaisesRegex(ValueError, "unterschiedliche IDs"):
            install_named_calculations(bootstrap, "header", (item, item))

    def test_definitions_roundtrip_without_changing_legacy_documents(self):
        from dataclasses import replace
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document

        base = GameDocument("Named", (scrolling_fixture(), destination_fixture()))
        raw = canonical_json(base)
        self.assertNotIn("named_calculations", raw)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        named = NamedCalculation("Signal", "Signal", ("Temperatur",), ("+", ("*", "Temperatur", 2), 3))
        changed = replace(base, named_calculations=(named,))
        self.assertEqual(parse_document(canonical_json(changed)).named_calculations, (named,))
        duplicate = replace(changed, named_calculations=(named, replace(named, id="second", label="signal")))
        with self.assertRaisesRegex(ValueError, "eindeutige Namen"):
            canonical_json(duplicate)

    def test_definitions_survive_combined_studio_save_and_story_refresh(self):
        from dataclasses import replace
        from pathlib import Path
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import compose_story_project

        story = (Path(__file__).parents[1] / "examples/mini_story.json").read_text()
        formula = NamedCalculation("Signal", "Signal", ("A", "B"), ("+", "A", "B"))
        document = parse_document(compose_story_project(story))
        authored = canonical_json(replace(document, named_calculations=(formula,)))
        restored_story, restored = parse_studio_project(canonical_studio_project(story, authored))
        self.assertEqual(parse_document(restored).named_calculations, (formula,))
        self.assertEqual(parse_document(compose_story_project(restored_story, restored)).named_calculations, (formula,))

    def test_assignment_consumes_result_in_same_expression_and_guards_game_values(self):
        from adventure_studio.scumm_named_calculation import CalculateWithNamedFormula
        operation = CalculateWithNamedFormula("Signal", "Output", (41, "var:grid:Data:1:2"))
        definition = NamedCalculation("Signal", "Signal", ("A", "B"), ("+", "A", "B"))
        operation.validate_definition({"Signal": definition})
        self.assertEqual(operation.references(), ("Output", "grid:Data:1:2"))
        self.assertEqual(operation.scummc({"Output": "ASOutput", "grid:Data:1:2": "ASData[0,1]"}.__getitem__,
                                         {"grid:Data:1:2": "ASGridReady"}.get),
                         "if (ASGridReady) { ASOutput = ResRoom::ASCalculation_Signal(41,ASData[0,1]); }")
        with self.assertRaisesRegex(ValueError, "nicht mehr"):
            operation.validate_definition({})
        with self.assertRaisesRegex(ValueError, "jede Eingabe"):
            operation.validate_definition({"Signal": NamedCalculation("Signal", "Signal", (), 0)})

    def test_interactions_reuse_one_definition_and_keep_call_sites_stable(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import game_variable_names, parse_document
        from adventure_studio.studio_sequences import remove_named_calculation, save_named_calculation
        from check_v6_linked_named_calculation import authored_station

        _, raw, identifier = authored_station()
        document = parse_document(raw)
        self.assertIn("CalibrationA", game_variable_names(document))
        self.assertIn("CalibrationB", game_variable_names(document))
        branch_source = inject_interaction_sequences(
            scummc_room_source(next(r for r in document.rooms if r.name == "Service")), "Service",
            document.interaction_sequences, document.actors, document.costumes,
            next(r for r in document.rooms if r.name == "Service"), document.sound_assets,
            room_cues=document.room_cues, inventory_rooms=document.rooms)
        self.assertIn(f"ASGameVar_CalibrationA = ResRoom::ASCalculation_{identifier}(20);", branch_source)
        self.assertIn(f"ASGameVar_CalibrationB = ResRoom::ASCalculation_{identifier}(8);", branch_source)
        with self.assertRaisesRegex(ValueError, "noch in einer Interaktion"):
            remove_named_calculation(raw, identifier)
        with self.assertRaisesRegex(ValueError, "wird verwendet"):
            save_named_calculation(raw, identifier, "Neue Eingabe", ("X",), ("+", "X", 1))
        raw, updated = save_named_calculation(raw, identifier, "Andere Beschriftung", ("Messwert",),
                                             ("+", ("*", "Messwert", 2), 1))
        self.assertEqual(updated, identifier)
        self.assertEqual(parse_document(raw).named_calculations[0].label, "Andere Beschriftung")

"""One ordinary interaction can choose among several puzzle outcomes."""
import json
from unittest import TestCase

from adventure_studio.scumm_cue_cases import CASES_CUE_KIND
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import edit_interaction_value_decision, replace_sequence_step, sequence_choices
import test_interaction_live_branch as fixture


class InteractionCaseSelectionTest(TestCase):
    def source(self, *, timed=False, escape=False):
        data, seq = fixture.InteractionLiveBranchTest.candidate()
        seq["skippable"] = escape
        seq["steps"][-2] = {
            "type": "cue_cases", "name": "ConsoleReady",
            "cases": [
                {"value": 1, "steps": [
                    {"type": "set_game_variable", "name": "ConsoleReady", "value": 2},
                    *([{"type": "delay_seconds", "seconds": 1}] if timed else []),
                    {"type": "set_game_variable", "name": "ConsoleResult", "value": 10}]},
                {"value": 2, "steps": []},
            ],
            "otherwise": [{"type": "set_game_variable", "name": "ConsoleResult", "value": 20}],
        }
        doc = parse_document(json.dumps(data))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        return fixture.InteractionLiveBranchTest.emit(doc)

    def test_selects_once_at_runtime_and_empty_match_skips_default(self):
        src = self.source()
        i = src.index("switch (ASGameVar_ConsoleReady)")
        normal = src[i:src.index("ASGameVar_ConsoleFinished = 1", i)]
        self.assertRegex(normal, r"case 1:\s*ASGameVar_ConsoleReady = 2;\s*ASGameVar_ConsoleResult = 10;\s*break;")
        self.assertRegex(normal, r"case 2:\s*break;\s*default:\s*ASGameVar_ConsoleResult = 20;")

    def test_escape_after_a_wait_inside_case_keeps_the_chosen_path(self):
        src = self.source(timed=True, escape=True)
        normal, override = src.split("delaySeconds(2);", 1)[1].split("override", 1)
        self.assertIn("switch (ASGameVar_ConsoleReady)", normal)
        self.assertRegex(normal, r"case 1:\s*ASBranchProgress = 1;\s*ASGameVar_ConsoleReady = 2;")
        self.assertRegex(override, r"if \(ASBranchProgress < 1\) \{\s*switch \(ASGameVar_ConsoleReady\)")
        self.assertIn("if (ASBranchProgress >= 1 && ASBranchProgress < 4) {", override)
        self.assertIn("if (ASBranchProgress >= 5 && ASBranchProgress < 7) {", override)
        self.assertNotIn("ASBranchProgress >= 4", override)
        self.assertNotRegex(override, r"\{\s*\}")
        self.assertRegex(override, r"if \(ASBranchProgress < 3\) \{\s*ASGameVar_ConsoleResult = 10;")
        self.assertEqual(override.count("ASGameVar_ConsoleResult = 10;"), 1)
        self.assertIn("ASGameVar_ConsoleFinished = 1;", override)

    def test_normal_editor_creates_and_adds_to_named_case_without_renaming_it(self):
        data, seq = fixture.InteractionLiveBranchTest.candidate()
        raw = canonical_json(parse_document(json.dumps(data)))
        identity = next(key for _, key in sequence_choices(raw) if key == "Service|StatusPanel|Pull")
        raw = edit_interaction_value_decision(raw, identity, (), "append", kind=CASES_CUE_KIND,
                                              target="var:ConsoleReady", cases_text="1, 2")
        number = len(seq["steps"])
        raw = edit_interaction_value_decision(raw, identity, ((number, "case=2"),), "append",
                                              kind="Spielvariable setzen", target="var:ConsoleResult", amount=42)
        updated = parse_document(raw)
        step = next(s for s in updated.interaction_sequences if s.verb == "Pull" and s.hotspot_id == "StatusPanel").steps[number]
        self.assertEqual(step.cases[1].steps[0].value, 42)
        with self.assertRaisesRegex(ValueError, "Entferne zuerst"):
            edit_interaction_value_decision(raw, identity, (), "replace", number, kind=CASES_CUE_KIND,
                                             target="var:ConsoleReady", cases_text="1")

        with self.assertRaisesRegex(ValueError, "eigenen Abschnitt"):
            replace_sequence_step(raw, identity, number, "Warten", None, None, None, 2)


    def test_timed_case_without_fallback_omits_empty_default(self):
        data, seq = fixture.InteractionLiveBranchTest.candidate()
        seq["skippable"] = False
        seq["steps"][-2] = {
            "type": "cue_cases", "name": "ConsoleReady",
            "cases": [{"value": 1, "steps": [{"type": "delay_seconds", "seconds": 1}]}],
            "otherwise": [],
        }
        src = fixture.InteractionLiveBranchTest.emit(parse_document(json.dumps(data)))
        switch = src[src.index("switch (ASGameVar_ConsoleReady)"):]
        self.assertRegex(switch, r"case 1:\s*delaySeconds\(1\);\s*break;\s*\}")

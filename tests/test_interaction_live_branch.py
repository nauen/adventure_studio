"""Contract: a running interaction can branch once on the current puzzle state."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, game_variable_names, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project


class InteractionLiveBranchTest(TestCase):
    @staticmethod
    def candidate():
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        room, object_id, verb = "Service", "StatusPanel", "Pull"
        for kind, field, amount in (
            ("Spielvariable setzen", "var:ConsoleReady", 0),
            ("Warten", None, 2),
            ("Spielvariable setzen", "var:ConsoleResult", 0),
            ("Spielvariable setzen", "var:ConsoleFinished", 1),
        ):
            raw = append_sequence_step(raw, room, object_id, verb, kind, None, None, field, amount)
        candidate = json.loads(raw)
        [interaction] = [entry for entry in candidate["interaction_sequences"]
                         if (entry["room"], entry["hotspot_id"], entry["verb"]) == (room, object_id, verb)]
        interaction["steps"][-2:-1] = [{
            "type": "branch_cue", "name": "ConsoleReady", "operator": "==", "value": 1,
            "when_true": [{"type": "set_game_variable", "name": "ConsoleResult", "value": 10}],
            "when_false": [{"type": "set_game_variable", "name": "ConsoleResult", "value": 20}],
        }]
        return candidate, interaction

    @staticmethod
    def emit(doc):
        room = "Service"
        area = next(entry for entry in doc.rooms if entry.name == room)
        return inject_interaction_sequences(
            scummc_room_source(area), room, doc.interaction_sequences, doc.actors,
            doc.costumes, area, doc.sound_assets, inventory_rooms=doc.rooms,
            room_cues=doc.room_cues)

    def test_reads_after_wait_and_continues_after_either_branch(self):
        candidate, _ = self.candidate()
        doc = parse_document(json.dumps(candidate))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        self.assertIn("ConsoleResult", game_variable_names(doc))
        emitted = self.emit(doc)
        expected = (r"delaySeconds\(2\);\s+if\s*\(ASGameVar_ConsoleReady == 1\)\s*\{\s*"
                    r"ASGameVar_ConsoleResult = 10;\s*\}\s*else\s*\{\s*"
                    r"ASGameVar_ConsoleResult = 20;\s*\}\s*ASGameVar_ConsoleFinished = 1;")
        self.assertRegex(emitted, re.compile(expected))

    def test_escape_replays_only_uncommitted_value_decisions(self):
        candidate, interaction = self.candidate()
        interaction["skippable"] = True
        branch = interaction["steps"][-2]
        branch["when_true"][0]["relative"] = True
        emitted = self.emit(parse_document(json.dumps(candidate)))
        normal, override = emitted.split("delaySeconds(2);", 1)[1].split("override", 1)
        comparison = "if (ASGameVar_ConsoleReady == 1)"
        change = "ASGameVar_ConsoleResult = ASGameVar_ConsoleResult + (10);"
        self.assertEqual(normal.count(comparison), 1)
        self.assertEqual(override.count(comparison), 1)
        self.assertEqual(normal.count(change), 1)
        self.assertEqual(override.count(change), 1)
        self.assertRegex(normal, r"ASCommittedSteps = 2;\s*ASGameVar_ConsoleFinished = 1;")
        self.assertRegex(override, r"if \(ASCommittedSteps < 2\) \{\s*if \(ASGameVar_ConsoleReady == 1\)")
        self.assertRegex(override, r"if \(ASCommittedSteps < 3\) \{\s*ASGameVar_ConsoleFinished = 1;")

    def test_selected_branch_can_change_a_room_object_and_keep_authored_skip_order(self):
        candidate, interaction = self.candidate()
        interaction["skippable"] = True
        state = lambda value: {"type": "set_object_state", "hotspot_id": "AlarmPanel", "state": value}
        interaction["steps"][-2]["when_true"].append(state(0))
        interaction["steps"][-2]["when_false"].append(state(1))
        interaction["steps"].insert(-3, state(1))
        interaction["steps"].append(state(1))
        doc = parse_document(json.dumps(candidate))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        code = self.emit(doc)
        body, override = code.split("ASGameVar_ConsoleReady = 0;", 1)[1].split("override", 1)
        self.assertRegex(body, r"setObjectState\(AlarmPanel,1\);\s*ASCommittedSteps = 2;\s*delaySeconds")
        self.assertRegex(override, r"if \(ASCommittedSteps < 3\) \{\s*if \(ASGameVar_ConsoleReady == 1\)")
        self.assertRegex(override, r"if \(ASCommittedSteps < 5\) \{\s*setObjectState\(AlarmPanel,1\);")

    def test_branch_object_state_rejects_nonlocal_or_missing_state(self):
        candidate, interaction = self.candidate()
        action = {"type": "set_object_state", "hotspot_id": "Other::AlarmPanel", "state": 1}
        branch = interaction["steps"][-2]
        branch["when_true"].append(action)
        with self.assertRaisesRegex(ValueError, "Objekt.*Raum"):
            parse_document(json.dumps(candidate))
        action.update(hotspot_id="AlarmPanel", state=7)
        with self.assertRaisesRegex(ValueError, "Zustand"):
            parse_document(json.dumps(candidate))

    def test_value_decision_does_not_run_a_terminal_action_inside_an_arm(self):
        candidate, interaction = self.candidate()
        interaction["steps"][-2]["when_true"] = [{"type": "end_game"}]
        with self.assertRaisesRegex(ValueError, "Wertänderungen, Objektzustände und Wartepunkte"):
            parse_document(json.dumps(candidate))

"""A chosen action branch can contain timing without repeating consequences."""
import json
from unittest import TestCase

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND
from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
from adventure_studio.studio_sequences import edit_interaction_value_decision, sequence_step_fields

from test_interaction_live_branch import InteractionLiveBranchTest


class TimedInteractionBranchTest(TestCase):
    def test_wait_within_chosen_arm_and_a_shared_continuation(self):
        candidate, interaction = InteractionLiveBranchTest.candidate()
        interaction["steps"][-2]["when_true"][:] = [
            {"type": "set_game_variable", "name": "ConsoleResult", "value": 10, "relative": True},
            {"type": "delay_seconds", "seconds": 2},
            {"type": "set_game_variable", "name": "ConsoleResult", "value": 1, "relative": True},
        ]
        candidate["interaction_sequences"] = [interaction]
        for skippable in (True, False):
            with self.subTest(skippable=skippable):
                interaction["skippable"] = skippable
                doc = parse_document(json.dumps(candidate))
                self.assertEqual(parse_document(canonical_json(doc)), doc)
                selected = next(iter(doc.interaction_sequences))
                self.assertIsInstance(selected.steps[-2].when_true[1], DelayStep)
                text = InteractionLiveBranchTest.emit(doc).split("case Pull:", 1)[1]
                normal = text.split("override", 1)[0]
                self.assertRegex(normal, r"(?s)ASGameVar_ConsoleResult \+ \(10\);"
                                       r".*delaySeconds\(2\);.*ASGameVar_ConsoleResult \+ \(1\);"
                                       r".*ASGameVar_ConsoleFinished = 1;")
                if skippable:
                    skip = text.split("override", 1)[1]
                    self.assertNotIn("delaySeconds(2);", skip)
                    self.assertIn("ASGameVar_ConsoleResult + (1);", skip)

    def test_wait_is_created_by_the_existing_authoring_action_api(self):
        candidate, interaction = InteractionLiveBranchTest.candidate()
        raw = json.dumps(candidate)
        identity = f'{interaction["room"]}|{interaction["hotspot_id"]}|{interaction["verb"]}'
        position = len(interaction["steps"]) - 2
        raw = edit_interaction_value_decision(raw, identity, ((position, "when_true"),),
                                             "append", kind="Warten", amount=2)
        self.assertEqual(sequence_step_fields(raw, identity, position)[0], BRANCH_CUE_KIND)
        authored = next(item for item in parse_document(raw).interaction_sequences
                        if (item.room, item.hotspot_id, item.verb) == ("Service", "StatusPanel", "Pull"))
        self.assertEqual(authored.steps[position].when_true[-1], DelayStep(2))

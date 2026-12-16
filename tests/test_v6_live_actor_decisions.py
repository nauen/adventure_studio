"""Named figure observations reach both regular decision editors and the compiler."""
import unittest

from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND
from adventure_studio.scumm_game_state_sample import game_state_description
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_interaction_decision_controls import _values
from adventure_studio.studio_room_cue_controls import cue_decision_choices
from adventure_studio.studio_sequences import edit_interaction_value_decision, edit_room_cue_action, sequence_choices
from station_live_cue_condition_fixture import CUE, ROOM, seed
import test_interaction_live_branch as branch_fixture
import json


class LiveActorDecisionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        candidate, interaction = branch_fixture.InteractionLiveBranchTest.candidate()
        cls.raw = json.dumps(candidate)
        cls.identity, = (value for _, value in sequence_choices(cls.raw)
                         if value == "Service|StatusPanel|Pull")
        cls.actor = parse_document(cls.raw).actors[0].id

    def test_normal_editor_offers_named_x_y_and_normalized_movement_not_raw_opcodes(self):
        names = dict((value, title) for title, value in _values(self.raw, self.identity, "main")[-1][2])
        for kind, title in (("actor-position-x", "Position X"),
                            ("actor-position-y", "Position Y"), ("actor-moving", "in Bewegung")):
            key = f"{kind}:{self.actor}"
            self.assertIn(title, names[key])
            self.assertIn(title, game_state_description(key))

    def test_running_interaction_keeps_both_arms_without_a_helper_variable(self):
        _, interaction = branch_fixture.InteractionLiveBranchTest.candidate()
        raw = edit_interaction_value_decision(
            self.raw, self.identity, (), "replace", len(interaction["steps"]) - 2,
            kind=BRANCH_CUE_KIND, target=f"actor-position-x:{self.actor}", comparison=">=",
            source=f"actor-position-y:{self.actor}")
        source = branch_fixture.InteractionLiveBranchTest.emit(parse_document(raw))
        self.assertIn(f"if (getObjectX({self.actor}) >= getObjectY({self.actor}))", source)
        self.assertIn("ASGameVar_ConsoleResult = 10;", source)
        self.assertIn("ASGameVar_ConsoleResult = 20;", source)

    def test_escape_replays_the_prior_position_before_its_first_decision(self):
        candidate, interaction = branch_fixture.InteractionLiveBranchTest.candidate()
        interaction["skippable"] = True
        interaction["steps"].insert(-2, {"type": "move_actor", "actor_id": self.actor, "x": 180, "y": 120})
        interaction["steps"][-2]["name"] = f"actor-position-x:{self.actor}"
        source = branch_fixture.InteractionLiveBranchTest.emit(parse_document(json.dumps(candidate)))
        normal, override = source.split("delaySeconds(2);", 1)[1].split("override", 1)
        comparison = f"if (getObjectX({self.actor}) == 1)"
        for portion in (normal, override):
            self.assertLess(portion.index(f"putActorAt({self.actor}, 180, 120"), portion.index(comparison))
            self.assertEqual(portion.count(comparison), 1)

    def test_background_branch_uses_boolean_motion_and_rejects_missing_figure(self):
        _, raw = seed()
        doc = parse_document(raw)
        cue = next(c for c in doc.room_cues if c.label == CUE)
        options = dict((value, title) for title, value in cue_decision_choices(doc, ROOM, cue.id))
        key = f"actor-moving:{self.actor}"
        self.assertIn(key, options)
        raw = edit_room_cue_action(raw, ROOM, cue.id, "steps", "replace", 1,
                                  kind=BRANCH_CUE_KIND, target_id=key, amount=1)
        raw = edit_room_cue_action(raw, ROOM, cue.id, "steps", "append",
                                  branch_path=((1, "when_true"),), kind="Spielvariable setzen",
                                  target_id="var:MovingResult", amount=8)
        source = branch_fixture.InteractionLiveBranchTest.emit(parse_document(raw))
        self.assertIn(f"(isActorMoving({self.actor}) != 0) == 1", source)
        with self.assertRaisesRegex(ValueError, "vorhandene Figur"):
            edit_room_cue_action(raw, ROOM, cue.id, "steps", "replace", 1,
                                 kind=BRANCH_CUE_KIND, target_id="actor-moving:NotAnActor", amount=1)

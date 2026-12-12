"""Goal validation ignores independent inventory permutations, never real gates."""
from dataclasses import replace
from pathlib import Path
from random import Random
import unittest

from adventure_studio.core import Action, Condition, Effect, Project, analyze, execute, monotone_goal_path, project_goal_state
from adventure_studio.story import Item, compile_story, verify_story
from adventure_studio.story_document import parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm


MINI = Path(__file__).resolve().parents[1] / "examples" / "mini_story.json"


class GoalProjectionTest(unittest.TestCase):
    def test_many_unreferenced_but_kept_objects_compile_and_keep_the_same_goal(self):
        story = parse_story_document(MINI.read_text())
        extra = tuple(Item(f"Spare{i}", f"Spare {i}", "Optional", "Harbor", keep_unreferenced=True)
                      for i in range(24))
        expanded = replace(story, items=(*story.items, *extra))
        self.assertEqual(verify_story(expanded), verify_story(story))
        proof = project_goal_state(compile_story(expanded))
        self.assertFalse(any("Spare" in name for name, _ in proof.initial))
        native = compile_story_to_scumm(expanded)
        room = next(item for item in native.rooms if item.name == "Harbor")
        self.assertEqual({spot.id for spot in room.hotspots if spot.pickup}, {item.id for item in expanded.items})

    def test_story_editor_accepts_many_independent_requirements_for_the_ending(self):
        from adventure_studio.studio_service import change_puzzle, describe_story
        from adventure_studio.story_document import canonical_story_json

        story = parse_story_document(MINI.read_text())
        extra = tuple(Item(f"Seal{i}", f"Seal {i}", "Required seal", "Harbor",
                           keep_unreferenced=True) for i in range(17))
        draft = canonical_story_json(replace(story, items=(*story.items, *extra)))
        requirements = ("Key", *(item.id for item in extra))
        # Save through the ordinary puzzle editor, reopen and run the actual adapter.
        edited = change_puzzle(draft, "Unlock", story.puzzles[0].title, requirements)
        reopened = parse_story_document(edited.story_json)
        path = describe_story(edited.story_json).playable_path
        self.assertEqual(len(path), 19)
        self.assertEqual(set(path[:-1]), {f"take:{item}" for item in requirements})
        self.assertEqual(path[-1], "solve:Unlock")
        native = compile_story_to_scumm(reopened)
        room = next(item for item in native.rooms if item.name == "Harbor")
        self.assertEqual({spot.id for spot in room.hotspots if spot.pickup}, set(requirements))

    def test_competing_action_that_can_consume_a_required_key_still_detects_softlock(self):
        p = Project((), (
            Action("open", "Open", (Condition("key.held"),), (Effect("door.open", True),)),
            Action("lose", "Lose", (Condition("key.held"),), (Effect("key.held", False),)),
            Action("take-note", "Take note", (), (Effect("note.held", True),)),
        ), (("door.open", False), ("key.held", True), ("note.held", False)), (Condition("door.open"),))
        reduced = project_goal_state(p)
        self.assertEqual([a.id for a in reduced.actions], ["open", "lose"])
        self.assertTrue(analyze(reduced).solvable)
        self.assertTrue(analyze(reduced).dead_ends)

    def test_monotone_proof_matches_exhaustive_search_and_its_route_replays(self):
        rng = Random(107)
        keys = tuple(f"test.k{i}" for i in range(6))
        for _ in range(150):
            actions = tuple(Action(
                f"action-{i}", f"Action {i}",
                tuple(Condition(k) for k in rng.sample(keys, rng.randrange(3)))
                + (Condition(f"once.{i}", False),),
                (Effect(rng.choice(keys), True), Effect(f"once.{i}", True)),
            ) for i in range(7))
            project = Project((), actions,
                              tuple((k, rng.choice((True, False))) for k in keys)
                              + tuple((f"once.{i}", False) for i in range(len(actions))),
                              (Condition(keys[0]), Condition(keys[1])))
            full = analyze(project)
            applicable, path = monotone_goal_path(project)
            self.assertTrue(applicable)
            self.assertEqual(path is not None, full.solvable)
            if path is not None:
                self.assertFalse(full.dead_ends)
                state = project.initial
                for action in path:
                    state = execute(project, state, action)
                self.assertTrue(dict(state)[keys[0]] and dict(state)[keys[1]])

    def test_one_way_writes_are_not_enough_when_another_action_can_disable_a_choice(self):
        project = Project((), (
            Action("open", "Open", (Condition("alarm.on", False),), (Effect("door.open", True),)),
            Action("alarm", "Alarm", (), (Effect("alarm.on", True),)),
        ), (("alarm.on", False), ("door.open", False)), (Condition("door.open"),))
        self.assertEqual(monotone_goal_path(project), (False, None))
        full = analyze(project)
        self.assertTrue(full.solvable)
        self.assertGreater(full.dead_ends, 0)

    def test_projection_preserves_goal_path_and_softlocks_across_small_finite_projects(self):
        rng = Random(53)
        keys = tuple(f"test.k{i}" for i in range(5))
        for _ in range(200):
            actions = tuple(Action(
                f"action-{i}", f"Action {i}",
                tuple(Condition(k, rng.choice((True, False)))
                      for k in rng.sample(keys, rng.randrange(3))),
                tuple(Effect(k, rng.choice((True, False)))
                      for k in rng.sample(keys, rng.randrange(1, 3))),
            ) for i in range(10))
            existing = Project((), actions,
                               tuple((k, rng.choice((True, False))) for k in keys), (Condition(keys[0]),))
            baseline, proof = analyze(existing), analyze(project_goal_state(existing))
            self.assertEqual((baseline.solvable, baseline.winning_path, bool(baseline.dead_ends)),
                             (proof.solvable, proof.winning_path, bool(proof.dead_ends)))

    def test_invalid_ignored_data_is_not_silently_removed(self):
        p = Project((), (Action("bad", "Bad action", (), (Effect("missing.key", False),)),),
                    (("done.flag", False),), (Condition("done.flag"),))
        with self.assertRaisesRegex(ValueError, "Unknown state key"):
            project_goal_state(p)

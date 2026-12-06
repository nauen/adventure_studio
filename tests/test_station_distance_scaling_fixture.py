"""Coordinates and expected palette branches for Station 7's two-figure trial."""
import unittest

from adventure_studio.scumm_actor_scale import ActorScaleStep, actor_scale_operations
from adventure_studio.scumm_proximity import DistanceEndpoint, DistancePredicate, distance_source


TECH = "SpeakerTechnician"
ROBOT = "SpeakerRobot"
POSITIONS = ((32, 85), (288, 135))
LIMIT = 300
# Name, Robot scale, native distance, marker shown by the Close interaction.
SAMPLES = (
    ("original", 255, 256, "near"),
    ("reduced-without-moving", 127, 341, "far"),
    ("restored-without-moving", 255, 256, "near"),
)


class StationDistanceScalingFixtureTest(unittest.TestCase):
    def test_scaling_alone_changes_the_native_branch_and_is_reversible(self):
        delta = max(abs(a - b) for a, b in zip(*POSITIONS))
        for name, scale, distance, visible in SAMPLES:
            with self.subTest(stage=name):
                self.assertEqual(delta * 255 // ((255 + scale) // 2), distance)
                self.assertEqual("near" if distance <= LIMIT else "far", visible)
                self.assertEqual(actor_scale_operations(ActorScaleStep(ROBOT, scale)),
                                 ("setActorIgnoreBoxes();", f"setActorScale({scale});"))

    def test_both_actor_presence_checks_and_scale_guard_precede_either_branch(self):
        left, right = DistanceEndpoint("actor", TECH), DistanceEndpoint("actor", ROBOT)
        for operator in ("<=", ">"):
            with self.subTest(operator=operator):
                source = distance_source(DistancePredicate(left, right, operator, LIMIT),
                                         actor_ids=(TECH, ROBOT), object_ids=(), width=320, height=200)
                guard, result = source.split(" ? ", 1)
                for actor in (TECH, ROBOT):
                    self.assertIn(f"getActorRoom({actor}) == VAR_ROOM", guard)
                self.assertIn(f"(getActorXScale({TECH}) + getActorXScale({ROBOT})) >= 2", guard)
                self.assertNotIn("getDistObjObj", guard)
                self.assertIn(f"getDistObjObj({TECH},{ROBOT}) {operator} {LIMIT}", result)
                self.assertTrue(result.endswith(" : 0)"))

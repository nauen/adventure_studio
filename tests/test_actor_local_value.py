from unittest import TestCase

from adventure_studio.scumm_actor_local_value import ActorLocalValue


class ActorLocalValueTest(TestCase):
    def test_selects_an_actor_without_sharing_another_actors_value(self):
        engineer, robot = ActorLocalValue("Engineer", 1), ActorLocalValue("Robot", 1)
        self.assertEqual(engineer.read(), "getActorAnimVar(Engineer,0)")
        self.assertEqual(robot.read(), "getActorAnimVar(Robot,0)")
        self.assertEqual(engineer.write(-513), ("setCurrentActor(Engineer);",
                                                "setActorAnimVar(0,-513);",
                                                "setCurrentActor(VAR_EGO);"))

    def test_exposes_the_last_actual_slot_without_narrowing_its_words(self):
        end = ActorLocalValue("Engineer", 27)
        self.assertEqual(end.read(), "getActorAnimVar(Engineer,26)")
        self.assertIn("setActorAnimVar(26,32767);", end.write(32767))
        self.assertIn("setActorAnimVar(26,-32768);", end.write(-32768))
        for value in (True, 32768, -32769):
            with self.subTest(value=value), self.assertRaises(ValueError):
                end.write(value)
        for slot in (True, 0, 28):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                ActorLocalValue("Engineer", slot)

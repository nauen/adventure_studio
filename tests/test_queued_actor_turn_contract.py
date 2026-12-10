from unittest import TestCase

from adventure_studio.scumm_queued_actor_turn import ActorTurnPolicyStep, QueuedActorTurnStep


class QueuedActorTurnContract(TestCase):
    def test_queued_west_is_not_an_immediate_heading_set(self):
        self.assertEqual(QueuedActorTurnStep("Guide", "W").scummc(),
                         ("setCurrentActor(Guide);", "actorTurnToDirection(270);"))

    def test_explicit_lock_and_release_are_distinct(self):
        self.assertEqual(ActorTurnPolicyStep("Guide", False).scummc()[-1], "setActorIgnoreTurnsOn();")
        self.assertEqual(ActorTurnPolicyStep("Guide", True).scummc()[-1], "setActorIgnoreTurnsOff();")
        with self.assertRaises(ValueError):
            ActorTurnPolicyStep("Guide", 1)
        with self.assertRaises(ValueError):
            QueuedActorTurnStep("Guide", "Northwest")

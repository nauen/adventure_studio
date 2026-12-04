import unittest

from adventure_studio.scumm_actor_cadence import ActorAnimationCadenceStep


class ActorAnimationCadenceTest(unittest.TestCase):
    def test_native_ticks_are_not_seconds_and_zero_is_not_a_pause_sentinel(self):
        for ticks in (0, 1, 24, 255):
            with self.subTest(ticks=ticks):
                self.assertEqual(ActorAnimationCadenceStep("SpeakerPilot", ticks).operation(),
                                 f"setActorAnimSpeed({ticks});")

    def test_invalid_operands_are_not_silently_truncated_or_retargeted(self):
        for ticks in (-1, 256, 1.5, False, "4", None):
            with self.subTest(ticks=ticks), self.assertRaises(ValueError):
                ActorAnimationCadenceStep("SpeakerPilot", ticks)
        with self.assertRaises(ValueError):
            ActorAnimationCadenceStep("", 4)

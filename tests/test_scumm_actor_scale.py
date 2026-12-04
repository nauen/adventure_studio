import unittest

from adventure_studio.scumm_actor_scale import ActorScaleStep, actor_scale_operations


class ActorScaleTest(unittest.TestCase):
    def test_explicit_automatic_mode_never_uses_an_integer_sentinel(self):
        self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", None)),
                         ("setActorFollowBoxes();",))
        self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", 0)),
                         ("setActorIgnoreBoxes();", "setActorScale(0);"))

    def test_manual_uses_native_uniform_scale_after_disabling_walkbox_scaling(self):
        for size in (1, 140, 255):
            with self.subTest(size=size):
                self.assertEqual(actor_scale_operations(ActorScaleStep("SpeakerHarborMaster", size)),
                                 ("setActorIgnoreBoxes();", f"setActorScale({size});"))

    def test_invalid_engine_operand_is_not_silently_truncated(self):
        for size in (-1, 256, False, 140.0, "140"):
            with self.subTest(size=size), self.assertRaises(ValueError):
                ActorScaleStep("SpeakerHarborMaster", size)
        with self.assertRaises(ValueError):
            ActorScaleStep("", 140)

"""Classic approach width uses the stored actor width, not scale."""
from unittest import TestCase

from adventure_studio.scumm_actor_approach_width import SetActorApproachWidthStep, SampleActorApproachWidthStep


class ActorApproachWidthTest(TestCase):
    def test_native_commands_keep_width_separate_from_scale_and_rendering(self):
        self.assertEqual(SetActorApproachWidthStep("Robot", 48).scummc(),
                         ("setCurrentActor(Robot);", "setActorWidth(48);"))
        self.assertEqual(SampleActorApproachWidthStep("Robot", "StoredWidth").scummc(),
                         "getActorWidth(Robot)")

    def test_the_native_save_width_is_not_narrowed_by_a_signed_push_literal(self):
        self.assertIn("setActorWidth(0);", SetActorApproachWidthStep("Robot", 0).scummc())
        self.assertIn("setActorWidth((VAR_ROOM - VAR_ROOM + 65) * 1000 + 535);",
                      SetActorApproachWidthStep("Robot", 65535).scummc())
        for invalid in (-1, 65536, 1.5):
            with self.subTest(width=invalid), self.assertRaisesRegex(ValueError, "65535"):
                SetActorApproachWidthStep("Robot", invalid)

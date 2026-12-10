"""Scope and commands for native actor reset, independently of editor bindings."""
from unittest import TestCase

from adventure_studio.scumm_actor_reset import ActorResetStep


class ActorResetContract(TestCase):
    def test_selects_an_actor_before_exactly_one_reset(self):
        for mode, command in (("keep_heading", "initActor"), ("face_south", "initActorQuick"),
                              ("animation_roles", "setActorDefaultFrames")):
            with self.subTest(mode=mode):
                self.assertEqual(ActorResetStep("Technician", mode).scummc(),
                                 ("setCurrentActor(Technician);", f"{command}();"))

    def test_ordinary_default_preserves_heading_and_invalid_modes_do_not_fall_through(self):
        self.assertEqual(ActorResetStep("Technician").scummc()[-1], "initActor();")
        with self.assertRaises(ValueError):
            ActorResetStep("Technician", "unknown")
        with self.assertRaises(ValueError):
            ActorResetStep("Actor);other(")

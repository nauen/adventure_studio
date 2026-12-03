"""Perspective varies with depth while a fixed scale retains the same silhouette area."""
import unittest

from adventure_studio.scumm_dialogue_probe import verify_workshop_scale_profile


class WorkshopScaleProfilesTests(unittest.TestCase):
    def test_perspective_proof_fails_for_equal_area_and_fixed_proof_fails_for_growth(self):
        verify_workshop_scale_profile(164, 468, "perspective")
        verify_workshop_scale_profile(200, 206, "fixed")
        for far, near, mode in ((164, 468, "fixed"), (200, 206, "perspective"),
                                (10, 300, "perspective"), (200, 65, "fixed")):
            with self.subTest(far=far, near=near, mode=mode), self.assertRaises(RuntimeError):
                verify_workshop_scale_profile(far, near, mode)

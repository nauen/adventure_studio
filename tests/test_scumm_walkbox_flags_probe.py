"""The native flag proof cannot pass with no actor or no positive control."""
import unittest

from adventure_studio.scumm_walkbox_flags_probe import verify_flag_reachability


class NativeWalkboxFlagChecks(unittest.TestCase):
    def cases(self):
        return {
            name: {"flags": bit, "routes": [[0, None, None], [None, 1, 2], [None, 1, 2]],
                   "frame_report": {"scroll_color_signature_passed": not bit},
                   "near_boundary_actor_pixels": 100}
            for name, bit in (("open", 0), ("locked", 64), ("invisible", 128), ("cleared", 0))
        }

    def test_exact_contrast(self):
        self.assertIsNone(verify_flag_reachability(self.cases()))

    def test_no_actor_and_disconnected_matrix_fail(self):
        cases = self.cases()
        cases["locked"]["near_boundary_actor_pixels"] = 0
        with self.assertRaisesRegex(RuntimeError, "actor not visible"):
            verify_flag_reachability(cases)
        cases = self.cases()
        cases["invisible"]["routes"][1][2] = None
        with self.assertRaisesRegex(RuntimeError, "BOXM"):
            verify_flag_reachability(cases)

    def test_restored_path_must_work(self):
        cases = self.cases()
        cases["cleared"]["frame_report"]["scroll_color_signature_passed"] = False
        with self.assertRaisesRegex(RuntimeError, "expected movement"):
            verify_flag_reachability(cases)

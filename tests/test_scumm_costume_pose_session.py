"""Use exact compiled two-layer COST data to verify retained pose state."""
from base64 import b64decode
import unittest

# Generated in the project from procedural artwork by pinned ScummC;
# actions/runs/47691296776/artifacts/16004694545.
COST = b64decode(
    "Q09TVAAAAi4mAgAAQ09j2RAREhMUFRYXGBkaGxwdHh8gISIjJCUmJygpKissLS4v6QEAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAA7wHxAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAVgEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB8AQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADiAQAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAAAAAEAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAgAAAwABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEABQAAAAAAeQAAAXr1"
    "AQMCEQIIAAgA/P/8/wAAAAAIQAMABQD///3/AAAAABAPBQAFAP7//f8AAAAAFgQRBBEEEQQA"
)
WALK, STAND, SHOW = 34, 50, 98


class CostumePoseSessionTest(unittest.TestCase):
    def test_selecting_animation_hides_and_shows_without_resetting_other_layers(self):
        from adventure_studio.scumm_costume_pose_session import (
            advance_costume_pose, select_costume_pose, visible_costume_pictures,
        )
        stand = select_costume_pose((), COST, STAND)
        self.assertEqual(visible_costume_pictures(stand), ((1, 0), (0, 0)))
        stand = advance_costume_pose(stand)
        self.assertEqual(visible_costume_pictures(stand), ((1, 0), (0, 1)))
        hidden = select_costume_pose(stand, COST, WALK)
        self.assertEqual(visible_costume_pictures(hidden), ((1, 0),))
        shown = select_costume_pose(hidden, COST, SHOW)
        self.assertEqual(visible_costume_pictures(shown), ((1, 0), (0, 1)))
        advanced = advance_costume_pose(hidden)
        self.assertEqual(visible_costume_pictures(advanced), ((1, 0),))
        shown = select_costume_pose(advanced, COST, SHOW)
        self.assertEqual(visible_costume_pictures(shown), ((1, 0), (0, 0)))
        self.assertEqual(visible_costume_pictures(stand), ((1, 0), (0, 1)))

    def test_cannot_invent_a_pose_for_an_already_empty_layer(self):
        from adventure_studio.scumm_costume_pose_session import select_costume_pose, visible_costume_pictures
        self.assertEqual(visible_costume_pictures(select_costume_pose((), COST, SHOW)), ())

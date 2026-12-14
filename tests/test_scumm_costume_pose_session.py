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

    def test_seek_and_preview_retained_pose_colors(self):
        from adventure_studio.scumm_costume_pose_session import (
            preview_costume_pose, seek_costume_pose, select_costume_pose,
        )
        palette = [(0, 0, 0)] * 256
        palette[17:19] = [(253, 115, 18), (62, 208, 220)]
        stand = select_costume_pose((), COST, STAND)
        hidden = select_costume_pose(seek_costume_pose(stand, 1), COST, WALK)
        # Native HIDE changes drawing, not geometry nor the animated cursor.
        for clip, state, expected in ((WALK, hidden, 0),
                (SHOW, select_costume_pose(hidden, COST, SHOW), 9),
                (SHOW, select_costume_pose(seek_costume_pose(hidden, 1), COST, SHOW), 15)):
            image, anchor = preview_costume_pose(COST, palette, clip, state)
            self.assertEqual((image.size, anchor), ((8, 8), (-4, -4)))
            self.assertEqual(sum(p == (62, 208, 220, 255) for p in image.getdata()), expected)

    def test_picture_advance_moves_only_subsequent_visible_limbs_in_this_pose(self):
        from struct import pack_into
        from adventure_studio.scumm_costume_tracks import render_costume_layers
        from adventure_studio.scumm_costume_view import _picture_offsets, read_costume_picture

        palette = [(0, 0, 0)] * 256
        palette[17:19] = [(253, 115, 18), (62, 208, 220)]
        _, _, offsets = _picture_offsets(COST)
        moved = bytearray(COST)
        pack_into("<hh", moved, 8 + offsets[1, 0] + 8, 6, -3)
        variants = ((1, (0,)), (0, (0,)))
        both = ((1, 0), (0, 0))
        front = read_costume_picture(COST, 0, 0)
        fore_color = (62, 208, 220, 255)

        def foreground(raw, slot, selected):
            image, (left, top) = render_costume_layers(raw, palette, slot, variants, selected)
            return {(left+x, top+y) for y in range(image.height) for x in range(image.width)
                    if image.getpixel((x, y)) == fore_color}

        base = foreground(COST, STAND, both)
        self.assertTrue(base)
        shifted = foreground(bytes(moved), STAND, both)
        self.assertEqual(shifted, {(x + 6, y + 3) for x, y in base})
        # The rear layer's cursor is irrelevant if it isn't being drawn.
        self.assertEqual(foreground(bytes(moved), STAND, ((0, 0),)), base)
        moved[15] &= 0x7f
        # The same selected picture order in the west-facing preview.
        self.assertGreater(front.width, 0)
        self.assertEqual(foreground(bytes(moved), STAND - 2, both), {(-x - 1, y) for x, y in shifted})

    def test_cannot_invent_a_pose_for_an_already_empty_layer(self):
        from adventure_studio.scumm_costume_pose_session import select_costume_pose, visible_costume_pictures
        self.assertEqual(visible_costume_pictures(select_costume_pose((), COST, SHOW)), ())

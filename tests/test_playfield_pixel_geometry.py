from unittest import TestCase

from adventure_studio.scumm_playfield_pixel import playfield_pixel_expression


class PlayfieldPixelGeometry(TestCase):
    def test_reads_visible_game_image_not_absolute_room_position(self):
        self.assertEqual(playfield_pixel_expression(319, 143), "getPixel(319,143)")
        self.assertEqual(playfield_pixel_expression(17, 83, (32, 96)), "getPixel(17,51)")

    def test_rejects_points_outside_active_image_before_export(self):
        for x, y in ((-1, 24), (320, 24), (12, 144), (12, -1), (12.5, 24), (True, 24)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                playfield_pixel_expression(x, y)
        with self.assertRaises(ValueError):
            playfield_pixel_expression(17, 96, (32, 96))

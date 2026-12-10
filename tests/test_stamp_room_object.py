"""Check the real native strip coordinates and the no-move argument."""
from unittest import TestCase

from adventure_studio.scumm_stamp_room_object import StampRoomObjectStep


class StampRoomObjectTest(TestCase):
    def test_native_strip_coordinates_and_actual_state(self):
        step = StampRoomObjectStep("Panel", 2, (80, 56))
        self.assertEqual(step.scummc(), "stampObject(Panel,10,7,2);")
        self.assertEqual(step.rendered_state, 2)

    def test_no_move_keeps_native_default_image(self):
        step = StampRoomObjectStep("Panel", 0)
        self.assertEqual(step.scummc(), "stampObject(Panel,-1,0,0);")
        self.assertEqual(step.rendered_state, 1)

    def test_no_rounding_or_out_of_range_operands(self):
        for point in ((78, 56), (-8, 24), (32768, 0), (False, 56), (80,)):
            with self.subTest(point=point), self.assertRaises(ValueError):
                StampRoomObjectStep("Panel", 2, point)
        with self.assertRaises(ValueError):
            StampRoomObjectStep("Panel", 256)

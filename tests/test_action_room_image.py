from unittest import TestCase

from adventure_studio.scumm_action_room_image import RoomActionImageStep, verb_bitmap_position


class RoomActionImageGeometryTest(TestCase):
    def test_draw_and_click_share_the_native_strip(self):
        step = RoomActionImageStep("ASCustomVerb0", "Marker")
        self.assertEqual(step.image_commands(14, 176, 24, 16), (
            "setCurrentVerb(ASCustomVerb0);", "setVerbOff();", "redrawVerb();",
            "setVerbImage(Marker);", "setVerbXY(8,176);",
        ))
        self.assertEqual(verb_bitmap_position(319, 192, 8, 8), (312, 192))

    def test_active_bar_geometry_not_an_arbitrary_import_limit(self):
        self.assertEqual(verb_bitmap_position(10, 168, 48, 32, 164), (8, 168))
        for args in ((319, 192, 16, 8), (10, 192, 16, 16), (10, 145, 16, 8, 152)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "Aktionsleiste"):
                verb_bitmap_position(*args)

    def test_the_source_is_an_existing_local_object_name(self):
        with self.assertRaises(ValueError):
            RoomActionImageStep("ASCustomVerb0", "OtherRoom::Marker")
        with self.assertRaises(ValueError):
            RoomActionImageStep("ASCustomVerb0", None).image_commands(8, 192, 16, 8)

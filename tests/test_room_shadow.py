from unittest import TestCase

from adventure_studio.scumm_room_shadow import RoomShadowStep


class RoomShadowTest(TestCase):
    def test_whole_room_uses_native_rgb_first(self):
        self.assertEqual(RoomShadowStep(128, 96, 256, 3, 10).scummc(),
                         "setRoomShadow(128,96,256,3,10);")

    def test_shift_orders_ranges_as_the_classic_kernel_expects(self):
        self.assertEqual(RoomShadowStep(128, 96, 256, 3, 10, (228, 255)).scummc(),
                         "shiftShadowPalette(3,10,128,96,256,228,256);")

    def test_guards_native_palette_ranges(self):
        for first, last, source in ((-1, 200, None), (6, 5, None), (0, 256, None),
                                    (3, 8, (32, 30)), (3, 8, (250, 256)), (True, 8, None)):
            with self.subTest(first=first,last=last,source=source), self.assertRaises(ValueError):
                RoomShadowStep(128, 96, 256, first, last, source)

    def test_selects_an_actor_without_switching_the_global_palette(self):
        from adventure_studio.scumm_room_shadow import ActorShadowStep

        self.assertEqual(ActorShadowStep("Hero", True).scummc(),
                         ("setCurrentActor(Hero);", "setActorShadowMode(32);"))
        self.assertEqual(ActorShadowStep("Hero", False).scummc()[1], "setActorShadowMode(0);")
        with self.assertRaises(ValueError):
            ActorShadowStep("Room::Hero", True)

from unittest import TestCase

from adventure_studio.scumm_room_box_queries import RoomBoxQuery, RoomBoxQueryKind as Kind


class RoomBoxQueriesTest(TestCase):
    def test_reads_real_native_geometry_and_current_flags(self):
        self.assertEqual(RoomBoxQuery(Kind.CONTAINS, (240, 110), 2).scummc(2),
                         "isInBox(240,110,2)")
        self.assertEqual(RoomBoxQuery(Kind.FIND, (-1, 200)).scummc(2), "getSpecialBox(-1,200)")
        self.assertEqual(RoomBoxQuery(Kind.ATTRIBUTES, box=2).scummc(2), "getBoxFlags(2)")

    def test_rejects_stale_box_before_native_indexing(self):
        for kind, point in ((Kind.CONTAINS, (8, 24)), (Kind.ATTRIBUTES, None)):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                RoomBoxQuery(kind, point, 2).scummc(1)

    def test_typed_operands_dont_inherit_other_modes(self):
        for args in ((Kind.FIND, (0, 0), 1), (Kind.ATTRIBUTES, (0, 0), 1),
                     (Kind.CONTAINS, (True, 1), 1), (Kind.CONTAINS, (5, 6), 255)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                RoomBoxQuery(*args)

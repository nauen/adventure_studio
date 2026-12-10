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

    def test_removal_preserves_which_authored_area_is_referenced(self):
        query = RoomBoxQuery(Kind.CONTAINS, (9, 20), 3)
        self.assertEqual(query.after_box_removed(1).scummc(2), "isInBox(9,20,2)")
        self.assertIs(query.after_box_removed(4), query)
        with self.assertRaisesRegex(ValueError, "Laufbereich 3"):
            query.after_box_removed(3)
        search = RoomBoxQuery(Kind.FIND, (9, 20))
        self.assertIs(search.after_box_removed(1), search)

    def test_only_saved_operands_round_trip_for_each_mode(self):
        for query in (RoomBoxQuery(Kind.CONTAINS, (0, 90), 1),
                      RoomBoxQuery(Kind.FIND, (30, 90)),
                      RoomBoxQuery(Kind.ATTRIBUTES, box=2)):
            with self.subTest(query=query):
                self.assertEqual(RoomBoxQuery.from_fields(query.fields()), query)
        # Editor-only revision metadata must not become part of the save schema.
        with self.assertRaises(ValueError):
            RoomBoxQuery.from_fields({"kind": "attributes", "box": 2, "revision": "old"})

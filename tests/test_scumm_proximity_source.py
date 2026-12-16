"""Future typed proximity can reuse the normal predicate expression compiler."""
import unittest

from adventure_studio.scumm_proximity import DistanceEndpoint, DistancePredicate, distance_source


class ProximitySourceTest(unittest.TestCase):
    def generate(self, left, right):
        return distance_source(DistancePredicate(left, right, "<=", 64),
                               actor_ids=("Guide", "Robot"), object_ids=("Relay",), width=320, height=200)

    def test_two_actors_need_a_real_branch_before_stock_distance(self):
        text = self.generate(DistanceEndpoint("actor", "Guide"), DistanceEndpoint("actor", "Robot"))
        self.assertIn("getActorRoom(Guide) == VAR_ROOM", text)
        self.assertIn("getActorRoom(Robot) == VAR_ROOM", text)
        guard, unsafe_only_inside_branch = text.split(" ? ", 1)
        self.assertIn("(getActorXScale(Guide) + getActorXScale(Robot)) >= 2", guard)
        self.assertNotIn("getDistObjObj", guard)
        self.assertIn("getDistObjObj(Guide,Robot) >= 0", unsafe_only_inside_branch)
        self.assertIn("getDistObjObj(Guide,Robot) <= 64", unsafe_only_inside_branch)
        self.assertTrue(text.endswith(" : 0)"))

    def test_object_and_room_point_are_commutative_and_typed(self):
        point = DistanceEndpoint("point", point=(40, 100))
        prop = DistanceEndpoint("object", "Relay")
        text = self.generate(point, prop)
        self.assertEqual(self.generate(prop, point), text)
        self.assertIn("getObjectOwner(Relay) == 15", text)
        self.assertIn("getDistObjPt(Relay,40,100)", text)
        self.assertIn("getDistPtPt(40,100,50,100)", self.generate(point, DistanceEndpoint("point", point=(50, 100))))

    def test_unavailable_assets_and_outside_points_fail_before_compiling(self):
        point = DistanceEndpoint("point", point=(40, 100))
        with self.assertRaises(ValueError):
            self.generate(point, DistanceEndpoint("object", "Offscreen"))
        with self.assertRaises(ValueError):
            self.generate(point, DistanceEndpoint("point", point=(320, 100)))
        with self.assertRaises(ValueError):
            DistanceEndpoint("actor", "BadName);")

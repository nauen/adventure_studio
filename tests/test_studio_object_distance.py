"""Existing actor selections and new movable room-object subjects share one form."""
import unittest

from adventure_studio.scumm_proximity import distance_source, relative_distance_target
from adventure_studio.studio_proximity import parse_relative_distance, relative_distance_selection


class StudioObjectDistanceTest(unittest.TestCase):
    def test_select_roundtrip_keeps_the_subject_resource_type(self):
        for kind, token in (("actor", "Marker"), ("object", "object@Marker")):
            with self.subTest(kind=kind):
                selection = relative_distance_selection("Marker", kind)
                self.assertEqual(selection, f"native:actor-distance:{token}")
                stored = selection + ":point:104:40"
                predicate = parse_relative_distance(stored, "<=", 48)
                self.assertEqual(predicate.left.kind, kind)
                self.assertEqual(relative_distance_target(predicate), stored)

    def test_room_objects_are_validated_on_both_sides_and_cannot_match_when_held(self):
        predicate = parse_relative_distance("native:actor-distance:object@Marker:object:Relay", ">", 48)
        options = dict(actor_ids=(), object_ids={"Marker","Relay"}, width=320, height=200)
        source = distance_source(predicate, **options)
        guard, comparison = source.split(" ? ",1)
        self.assertIn("getObjectOwner(Marker) == 15",guard)
        self.assertIn("getObjectOwner(Relay) == 15",guard)
        self.assertIn("getDistObjObj(Marker,Relay) > 48",comparison)
        for subset in ({"Relay"},{"Marker"}):
            with self.assertRaisesRegex(ValueError, "Objekt aus diesem Raum"):
                distance_source(predicate, **{**options, "object_ids":subset})

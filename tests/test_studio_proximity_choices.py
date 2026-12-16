from types import SimpleNamespace
import unittest

from adventure_studio.studio_proximity import (DISTANCE_POINT, distance_point_fields, distance_point_token,
                                               parse_relative_distance, relative_distance_choices,
                                               relative_distance_target)


class RelativeDistanceChoicesTest(unittest.TestCase):
    def test_roundtrip_keeps_the_named_endpoint(self):
        for suffix in ("object:Relay", "actor:Guide", "point:40:100"):
            stored = f"native:actor-distance:Tech:{suffix}"
            self.assertEqual(relative_distance_target(parse_relative_distance(stored, "<=", 64)), stored)

    def test_choices_resolve_names_without_requiring_raw_ids(self):
        relay = SimpleNamespace(id="Relay", label="Ersatzrelais")
        actors = [SimpleNamespace(id=name, display_name="Wartung") for name in ("Tech", "Guide")]
        self.assertEqual(relative_distance_choices([relay], actors), [
            ("Raumobjekt: Ersatzrelais", "object:Relay"),
            ("Figur: Wartung (Tech)", "actor:Tech"), ("Figur: Wartung (Guide)", "actor:Guide"),
            ("Raumpunkt", DISTANCE_POINT),
        ])

    def test_invalid_point_and_unknown_shape_fail(self):
        for suffix in ("object:Relay:invalid", "point:40.5:100", "actor:Robot);"):
            with self.assertRaises(ValueError):
                parse_relative_distance(f"native:actor-distance:Tech:{suffix}", "<=", 64)

    def test_authored_point_is_checked_in_the_room_and_reopens_as_two_coordinates(self):
        token = distance_point_token(80, 130.0, width=320, height=200)
        self.assertEqual(token, "point:80:130")
        self.assertEqual(distance_point_fields(token), (DISTANCE_POINT, 80, 130))
        self.assertEqual(distance_point_fields("actor:Guide"), ("actor:Guide", None, None))
        self.assertEqual(distance_point_fields(DISTANCE_POINT), (DISTANCE_POINT, None, None))
        for x, y in ((-1, 0), (320, 130), (80, 200), (80.5, 130), (None, 130), (True, 130)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                distance_point_token(x, y, width=320, height=200)

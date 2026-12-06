from types import SimpleNamespace
import unittest

from adventure_studio.studio_proximity import (parse_relative_distance, relative_distance_choices,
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
        ])

    def test_invalid_point_and_unknown_shape_fail(self):
        for suffix in ("object:Relay:invalid", "point:40.5:100", "actor:Robot);"):
            with self.assertRaises(ValueError):
                parse_relative_distance(f"native:actor-distance:Tech:{suffix}", "<=", 64)

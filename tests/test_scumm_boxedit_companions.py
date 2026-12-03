"""Assemble explicit companion files without guessing routes or scale."""
import unittest

from adventure_studio.scumm_boxedit_io import read_boxedit
from test_scumm_boxedit_io import block, NAMED, NATIVE, ROUTES, SCALES


class WalkboxCompanionTests(unittest.TestCase):
    def merge(self, *args, **kwargs):
        try:
            from adventure_studio.scumm_boxedit_companions import assemble_walkbox_resources
        except ImportError:
            self.fail("Studio cannot assemble separate BOXD, BOXM and SCAL files")
        return assemble_walkbox_resources(*args, **kwargs)

    def test_native_keeps_original_geometry_and_existing_suffix_order(self):
        scale = block(b"SCAL", SCALES)
        routes = block(b"BOXM", b"\xff" + ROUTES)
        data = self.merge(NATIVE + scale, route_file=routes)
        self.assertEqual(data, NATIVE + scale + routes)
        self.assertEqual(read_boxedit(data).reserved_zero, read_boxedit(NATIVE).reserved_zero)

    def test_named_compiler_bundle_puts_boxm_before_scal_and_preserves_payload(self):
        scale = block(b"SCAL", SCALES)
        routes = block(b"BOXM", ROUTES)
        data = self.merge(NAMED + scale, route_file=routes)
        self.assertEqual(data, NAMED + routes + scale)
        self.assertTrue(read_boxedit(data).compiler_bundle)

    def test_original_geometry_and_two_companions_require_no_manual_concatenation(self):
        scale = block(b"SCAL", SCALES)
        routes = block(b"BOXM", ROUTES)
        self.assertEqual(self.merge(NAMED, route_file=routes, scale_file=scale), NAMED + routes + scale)

    def test_absence_or_conflicts_do_not_invent_or_replace_data(self):
        scale = block(b"SCAL", SCALES)
        routes = block(b"BOXM", ROUTES)
        with self.assertRaisesRegex(ValueError, "BOXM.*SCAL"):
            self.merge(NATIVE)
        with self.assertRaisesRegex(ValueError, "SCAL"):
            self.merge(NATIVE, route_file=routes)
        with self.assertRaisesRegex(ValueError, "SCAL"):
            self.merge(NATIVE + scale + routes, scale_file=block(b"SCAL", bytes(32)))
        self.assertEqual(self.merge(NATIVE + scale + routes, route_file=routes), NATIVE + scale + routes)

    def test_bad_companion_type_length_or_topology_fails_before_assembly(self):
        scale = block(b"SCAL", SCALES)
        for route in (scale, block(b"BOXM", bytes([0, 0, 15]) + ROUTES), block(b"BOXM", ROUTES) + scale):
            with self.subTest(route=route), self.assertRaises(ValueError):
                self.merge(NATIVE, route_file=route, scale_file=scale)

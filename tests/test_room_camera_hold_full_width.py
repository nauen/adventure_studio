"""Existing room camera holds should not impose a demonstration-length limit."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import author_room_camera_plan
from test_scumm_camera_cues import scrolling_fixture, destination_fixture


class RoomCameraHoldFullWidthTest(unittest.TestCase):
    def test_roundtrip_keeps_native_positive_unsigned_tick_operand(self):
        raw = canonical_json(GameDocument("CameraHoldWidth", (scrolling_fixture(), destination_fixture())))
        for ticks in (120, 601, 65535):
            with self.subTest(ticks=ticks):
                saved = author_room_camera_plan(raw, "Harbor", 390, 100,
                                                f"set:160;hold:{ticks};pan:480;wait",
                                                stationary_actor=True)
                room = parse_document(saved).rooms[0]
                self.assertEqual(room.camera_cues[1].ticks, ticks)
                self.assertIn(f"delay({ticks});", scummc_room_source(room))
        with self.assertRaises(ValueError):
            author_room_camera_plan(raw, "Harbor", 390, 100, "hold:65536")

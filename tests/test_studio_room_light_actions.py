"""Existing interaction editing path for native room palette controls."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.scumm_room_palette_actions import RoomColor, RoomLight
from adventure_studio.studio_sequences import (
    append_sequence_step, replace_sequence_step, sequence_step_fields, sequence_steps,
)


class StudioRoomLightingTest(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("Lights", (scrolling_fixture(), destination_fixture())))
        self.identity = "Harbor|Key|Close"

    def add(self, raw, kind, amount=1, x=None, y=None, value=None):
        return append_sequence_step(raw, "Harbor", "Key", "Close", kind,
                                    None, None, None, amount, x, y, "S", value)

    def test_edit_round_trip_reloads_exact_room_color_and_range(self):
        raw = self.add(self.raw, "Raumfarbe setzen", 6, value="#c81efa")
        raw = self.add(raw, "Raumlicht färben", x=6, y=8, value="128, 64, 255")
        raw = self.add(raw, "Raumhelligkeit ändern", 420, 42, 255)
        self.assertEqual(parse_document(raw).interaction_sequences[0].steps,
                         (RoomColor(6, 200, 30, 250), RoomLight(6, 8, 128, 64, 255),
                          RoomLight(42, 255, 420, 420, 420)))
        self.assertIn("6", sequence_steps(raw, self.identity)[0])
        self.assertEqual(sequence_step_fields(raw, self.identity, 0)[8], "#c81efa")
        fields = sequence_step_fields(raw, self.identity, 1)
        self.assertEqual((fields[0], fields[5], fields[6], fields[8]),
                         ("Raumlicht färben", 6, 8, "128, 64, 255"))
        replacement = replace_sequence_step(raw, self.identity, 1, *fields)
        self.assertEqual(replacement, raw)

    def test_room_preview_changes_only_the_selected_original_palette_slots(self):
        from adventure_studio.studio_sequences import render_room_palette_action_preview

        room = parse_document(self.raw).rooms[0]
        before, after = render_room_palette_action_preview(
            self.raw, "Harbor", "Raumlicht färben", None, 2, 2, "128, 64, 255",
        )
        self.assertEqual(before.size, (640, 200))
        for index, expected in ((0, (70, 130, 190)), (2, (120, 43, 95))):
            offset = room.pixels.index(index)
            point = (offset % before.width, offset // before.width)
            self.assertEqual(before.getpixel(point), room.palette[index])
            self.assertEqual(after.getpixel(point), expected)

    def test_invalid_form_rejects_reversed_range_and_nonintegral_channels(self):
        for kind, amount, x, y, value in (
            ("Raumhelligkeit ändern", 256, 8, 6, None),
            ("Raumlicht färben", 1, 5, 6, "120,1.5,256"),
            ("Raumfarbe setzen", 256, 5, 6, "#010203"),
            ("Raumfarbe setzen", 8, 5, 6, "#01020g"),
        ):
            with self.subTest(kind=kind, value=value), self.assertRaises(ValueError):
                self.add(self.raw, kind, amount, x, y, value)

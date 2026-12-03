"""ScummC's immediate fades use direction-specific native effect numbers."""
from json import dumps, loads
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_step_fields, set_sequence_skippable,
)


class RoomFadeTests(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("RoomFade", (scrolling_fixture(), destination_fixture())))
        self.identity = "Harbor|Key|Close"

    def author(self, *cues):
        raw = self.raw
        for label, amount in cues:
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", label,
                                       None, None, None, amount)
        return raw

    def native(self, raw):
        document = parse_document(set_sequence_skippable(raw, self.identity, True))
        return inject_interaction_sequences(scummc_room_source(document.rooms[0]), "Harbor",
                                            document.interaction_sequences, (), (),
                                            document.rooms[0]).split("} override {", 1)

    def test_roundtrip_and_skip_reveal(self):
        raw = self.author(("Bild ausblenden", 128), ("Warten", 2), ("Bild einblenden", 134))
        raw = canonical_json(parse_document(raw))
        self.assertEqual(sequence_step_fields(raw, self.identity, 0)[0:5],
                         ("Bild ausblenden", None, None, None, 128))
        self.assertEqual(sequence_step_fields(raw, self.identity, 2)[0:5],
                         ("Bild einblenden", None, None, None, 134))
        normal, skip = self.native(raw)
        self.assertLess(normal.index("fadeOut(128);"), normal.index("delaySeconds(2);"))
        self.assertLess(normal.index("delaySeconds(2);"), normal.index("fadeIn(134);"))
        self.assertIn("fadeIn(0);", skip)
        self.assertNotIn("fadeOut(", skip)
        self.assertNotIn("delaySeconds(", skip)

    def test_skip_preserves_deliberate_black_and_zero_does_not_replace_a_reveal(self):
        normal, skip = self.native(self.author(("Bild einblenden", 1), ("Bild ausblenden", 6)))
        self.assertIn("fadeOut(6);", normal)
        self.assertIn("fadeOut(129);", skip)
        self.assertNotIn("fadeOut(6);", skip)
        _, skip = self.native(self.author(("Bild einblenden", 1), ("Bild ausblenden", 0)))
        self.assertLess(skip.index("fadeIn(0);"), skip.index("fadeOut(0);"))
        self.assertNotIn("fadeOut(129);", skip)

    def test_v6_effect_choices_are_directional_and_loaded_json_validates(self):
        for value in (0, 1, 2, 3, 4, 5, 6, 128, 129, 130, 131, 132, 133, 134, 135):
            self.author(("Bild einblenden", value))
        for value in (0, 1, 2, 3, 4, 5, 6, 128, 129, 134, 135):
            self.author(("Bild ausblenden", value))
        for value in (7, 127, 130, 131, 132, 133, 136, -1, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.author(("Bild ausblenden", value))
        data = loads(self.author(("Bild einblenden", 130)))
        data["interaction_sequences"][0]["steps"][0]["direction"] = "out"
        with self.assertRaisesRegex(ValueError, "SCUMM-v6 fade"):
            parse_document(dumps(data))

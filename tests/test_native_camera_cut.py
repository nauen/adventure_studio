"""Instant reframe and moving pan share the regular sequence editor."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_step_fields, set_sequence_skippable,
)
from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


class NativeCameraCutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.target = ("Harbor", "HarborNote", "Close")

    def author(self, steps):
        raw = self.raw
        for kind, x in steps:
            raw = append_sequence_step(raw, *self.target, kind, None, None, None, 1, x=x)
        return raw

    def compiled(self, raw):
        document = parse_document(raw)
        room = next(r for r in document.rooms if r.name == self.target[0])
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms)

    def test_existing_pan_and_instant_cut_roundtrip(self):
        raw = self.author((("Kamera schwenken", 460), ("Kamera direkt setzen", 240)))
        document = parse_document(raw)
        self.assertEqual(raw, canonical_json(document))
        key = "|".join(self.target)
        for i, kind, x in [(0, "Kamera schwenken", 460), (1, "Kamera direkt setzen", 240)]:
            form = sequence_step_fields(raw, key, i)
            self.assertEqual((form[0], form[5]), (kind, x))
        source = self.compiled(raw)
        self.assertLess(source.index("panCameraTo(460);"), source.index("setCameraAt(240);"))
        self.assertNotIn("panCameraTo(240);", source)

    def test_native_skip_keeps_last_target_without_turning_cut_into_pan(self):
        raw = self.author((("Kamera schwenken", 460), ("Kamera direkt setzen", 239)))
        raw = set_sequence_skippable(raw, "|".join(self.target), True)
        source = self.compiled(raw)
        self.assertEqual(source.count("setCameraAt(239);"), 2)
        self.assertNotIn("panCameraTo(239);", source)

    def test_sampled_x_cuts_in_authored_order_on_escape(self):
        action = "Kamera auf gemerkte Position setzen"
        raw = self.author((("Kamera direkt setzen", 240),))
        raw = append_sequence_step(raw, *self.target, "Spielvariable setzen", None, None, "var:Focus", 460)
        raw = append_sequence_step(raw, *self.target, action, None, None, "var:Focus", None)
        raw = append_sequence_step(raw, *self.target, "Spielvariable setzen", None, None, "var:Focus", 230)
        key = "|".join(self.target)
        raw = set_sequence_skippable(raw, key, True)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, key, 2)[:4], (action, None, None, "var:Focus"))
        source = self.compiled(raw)
        for part in source.split("} override {", 1):
            order = tuple(part.index(fragment) for fragment in
                          ("setCameraAt(240);", "ASGameVar_Focus = 460;",
                           "setCameraAt(ASGameVar_Focus);", "ASGameVar_Focus = 230;"))
            self.assertEqual(tuple(sorted(order)), order)
            self.assertIn("ASGameVar_Focus >= 0 && ASGameVar_Focus < 640", part)
        self.assertIn("ASCommittedSteps < 3", source.split("} override {", 1)[1])

    def test_pan_to_sampled_x_waits_and_keeps_authored_value_on_escape(self):
        action = "Kamera zu gemerkter Position schwenken"
        raw = self.author((("Kamera direkt setzen", 160),))
        raw = append_sequence_step(raw, *self.target, "Spielvariable setzen", None, None, "var:Focus", 460)
        raw = append_sequence_step(raw, *self.target, action, None, None, "var:Focus", None)
        raw = append_sequence_step(raw, *self.target, "Auf Kamera warten", None, None, None, None)
        raw = append_sequence_step(raw, *self.target, "Spielvariable setzen", None, None, "var:Focus", 240)
        key = "|".join(self.target)
        raw = set_sequence_skippable(raw, key, True)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, key, 2)[:4], (action, None, None, "var:Focus"))
        source = self.compiled(raw)
        for part in source.split("} override {", 1):
            order = tuple(part.index(fragment) for fragment in
                          ("ASGameVar_Focus = 460;", "panCameraTo(ASGameVar_Focus);",
                           "waitForCamera();", "ASGameVar_Focus = 240;"))
            self.assertEqual(tuple(sorted(order)), order)
            self.assertIn("ASGameVar_Focus >= 0 && ASGameVar_Focus < 640", part)
        self.assertNotIn("setCameraAt(ASGameVar_Focus);", source)

    def test_invalid_cut_has_no_silent_fallback(self):
        for x in (-1, 640, 200.5):
            with self.subTest(x=x), self.assertRaises(ValueError):
                self.author((("Kamera direkt setzen", x),))

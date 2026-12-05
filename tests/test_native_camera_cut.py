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

    def test_invalid_cut_has_no_silent_fallback(self):
        for x in (-1, 640, 200.5):
            with self.subTest(x=x), self.assertRaises(ValueError):
                self.author((("Kamera direkt setzen", x),))

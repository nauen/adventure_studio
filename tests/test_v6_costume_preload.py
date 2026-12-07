"""Preparing a named costume is not the same operation as changing outfits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from calibrate_v6_costume_preload import COSTUME, PREP_PANEL, ROOM, VERB, costume_fixture


LABEL = "Kostüm vorladen"


class V6CostumePreloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = costume_fixture(Path(work))

    def step(self, costume):
        return append_sequence_step(self.native, ROOM, PREP_PANEL, VERB, LABEL, None, None, costume, None)

    def test_exact_costume_roundtrips_and_preloads_without_setting_any_actor(self):
        raw = self.step(COSTUME)
        raw = set_sequence_skippable(raw, f"{ROOM}|{PREP_PANEL}|{VERB}", True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        self.assertNotIn(COSTUME, {actor.costume for actor in doc.actors})
        seq, = (seq for seq in doc.interaction_sequences if
                (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PREP_PANEL, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        default = scummc_room_source(room)
        emitted = inject_interaction_sequences(default, ROOM, (seq,), doc.actors, doc.costumes, room)
        normal, override = emitted.split("} override {", maxsplit=1)
        self.assertIn(f"loadCostume(ResRoom::{COSTUME}Cost);", normal)
        self.assertNotIn("loadCostume", override)
        self.assertEqual(emitted.count("setActorCostume("), default.count("setActorCostume("))
        self.assertEqual(emitted.count("startRoom("), default.count("startRoom("))

    def test_unknown_or_missing_costume_is_rejected(self):
        for target in ("Unbekannt", None):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "Kostüm"):
                self.step(target)

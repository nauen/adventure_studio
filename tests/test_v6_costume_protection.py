"""Named costume protection and release, independent of entering the wardrobe."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from calibrate_v6_costume_preload import COSTUME, PREP_PANEL, ROOM, VERB, costume_fixture


PROTECT = "Kostüm im Speicher halten"
RELEASE = "Kostüm-Speicherschutz aufheben"
IDENTITY = f"{ROOM}|{PREP_PANEL}|{VERB}"


class V6CostumeProtectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = costume_fixture(Path(work))

    def append(self, raw, label, target=COSTUME):
        return append_sequence_step(raw, ROOM, PREP_PANEL, VERB, label, None, None, target, None)

    def test_roundtrip_protection_without_loading_changing_or_evicting_any_costume(self):
        raw = self.append(self.append(self.native, PROTECT), RELEASE)
        raw = set_sequence_skippable(raw, IDENTITY, True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(sequence_step_fields(reopened, IDENTITY, 0)[:4], (PROTECT, None, None, COSTUME))
        self.assertEqual(sequence_step_fields(reopened, IDENTITY, 1)[:4], (RELEASE, None, None, COSTUME))
        doc = parse_document(reopened)
        seq, = (seq for seq in doc.interaction_sequences if
                (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PREP_PANEL, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        default = scummc_room_source(room)
        emitted = inject_interaction_sequences(default, ROOM, (seq,), doc.actors, doc.costumes, room)
        normal, override = emitted.split("} override {", maxsplit=1)
        lock = f"lockCostume(ResRoom::{COSTUME}Cost);"
        unlock = f"unlockCostume(ResRoom::{COSTUME}Cost);"
        operations = [line.strip() for line in normal.splitlines()]
        self.assertLess(operations.index(lock), operations.index(unlock))
        self.assertNotIn(lock, {line.strip() for line in override.splitlines()})
        self.assertIn(unlock, override)
        for opcode in ("loadCostume", "nukeCostume", "setActorCostume", "startRoom"):
            self.assertEqual(emitted.count(f"{opcode}("), default.count(f"{opcode}("))

    def test_unknown_or_missing_costumes_are_rejected(self):
        for label in (PROTECT, RELEASE):
            for target in ("Unbekannt", None):
                with self.subTest(label=label, target=target), self.assertRaisesRegex(ValueError, "Kostüm"):
                    self.append(self.native, label, target)

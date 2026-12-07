"""A named hint changes an eviction candidate, not an actor or a cache lock."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from calibrate_v6_costume_preload import COSTUME, PREP_PANEL, ROOM, VERB, costume_fixture


LABEL = "Kostüm zur Freigabe vormerken"
IDENTITY = f"{ROOM}|{PREP_PANEL}|{VERB}"


class V6CostumePriorityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = costume_fixture(Path(work))

    def test_roundtrip_emits_only_native_hint_and_does_not_repeat_it_when_skipped(self):
        raw = append_sequence_step(self.native, ROOM, PREP_PANEL, VERB, LABEL, None, None, COSTUME, None)
        raw = set_sequence_skippable(raw, IDENTITY, True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(sequence_step_fields(reopened, IDENTITY, 0)[:4], (LABEL, None, None, COSTUME))
        doc = parse_document(reopened)
        seq, = (seq for seq in doc.interaction_sequences if
                (seq.room, seq.hotspot_id, seq.verb) == (ROOM, PREP_PANEL, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        default = scummc_room_source(room)
        emitted = inject_interaction_sequences(default, ROOM, (seq,), doc.actors, doc.costumes, room)
        normal, override = emitted.split("} override {", maxsplit=1)
        self.assertIn(f"nukeCostume(ResRoom::{COSTUME}Cost);", normal)
        self.assertNotIn("nukeCostume", override)
        for opcode in ("loadCostume", "lockCostume", "unlockCostume", "setActorCostume", "startRoom"):
            self.assertEqual(emitted.count(f"{opcode}("), default.count(f"{opcode}("))

    def test_unknown_costume_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Kostüm"):
            append_sequence_step(self.native, ROOM, PREP_PANEL, VERB, LABEL, None, None, "Missing", None)

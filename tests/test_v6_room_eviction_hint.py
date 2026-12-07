"""A named room can be marked without unlocking, loading or entering it."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from test_v6_room_preload import ROOM, TARGET, HOTSPOT, VERB
from test_v6_room_retention import PROTECT, RELEASE


HINT = "Raum zur Freigabe vormerken"


class V6RoomEvictionHintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def step(self, raw, label, target=TARGET):
        return append_sequence_step(raw, ROOM, HOTSPOT, VERB, label, None, None, target, None)

    def test_roundtrip_marks_only_and_does_not_repeat_on_escape(self):
        raw = self.native
        for label in (PROTECT, HINT, RELEASE):
            raw = self.step(raw, label)
        raw = set_sequence_skippable(raw, f"{ROOM}|{HOTSPOT}|{VERB}", True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        seq, = (seq for seq in doc.interaction_sequences if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        default = scummc_room_source(room)
        emitted = inject_interaction_sequences(default, ROOM, (seq,), doc.actors, doc.costumes, room)
        normal, override = emitted.split("} override {", maxsplit=1)
        self.assertIn("room Reactor;", emitted)
        wanted = ["lockRoom(Reactor);", "nukeRoom(Reactor);", "unlockRoom(Reactor);"]
        normal_lines = [line.strip() for line in normal.splitlines() if line.strip() in wanted]
        self.assertEqual(normal_lines, wanted)
        self.assertNotIn("nukeRoom(Reactor);", override)
        self.assertIn("unlockRoom(Reactor);", override)
        for opcode in ("loadRoom", "startRoom", "setCameraAt"):
            self.assertEqual(emitted.count(f"{opcode}("), default.count(f"{opcode}("))

    def test_unknown_room_is_not_a_free_form_target(self):
        with self.assertRaisesRegex(ValueError, "Raum"):
            self.step(self.native, HINT, "Unbekannt")

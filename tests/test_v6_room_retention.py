"""Named room protection stays separate from preparation and entry."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from test_v6_room_preload import LABEL, ROOM, TARGET, HOTSPOT, VERB


PROTECT = "Raum im Speicher halten"
RELEASE = "Raum-Speicherschutz aufheben"


class V6RoomRetentionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def append(self, raw, label, target=TARGET):
        return append_sequence_step(raw, ROOM, HOTSPOT, VERB, label, None, None, target, None)

    def generated(self, raw):
        _, restored = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(restored)
        seq, = (s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, HOTSPOT, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        source = scummc_room_source(room)
        emitted = inject_interaction_sequences(source, ROOM, (seq,), doc.actors, doc.costumes, room)
        return source, emitted

    def test_roundtrip_protection_without_loading_transition_or_eviction(self):
        raw = self.append(self.append(self.native, PROTECT), RELEASE)
        before, source = self.generated(raw)
        self.assertIn("room Reactor;", source)
        self.assertEqual(source.count("lockRoom(Reactor);") - source.count("unlockRoom(Reactor);"), 1)
        self.assertEqual(source.count("unlockRoom(Reactor);"), 1)
        self.assertLess(source.index("\n            lockRoom(Reactor);"), source.index("unlockRoom(Reactor);"))
        for opcode in ("loadRoom", "startRoom", "nukeRoom", "setCameraAt"):
            self.assertEqual(source.count(f"{opcode}("), before.count(f"{opcode}("), opcode)

    def test_skip_resolves_final_protection_per_room_without_preloading_again(self):
        raw = self.native
        for label, target in ((LABEL, TARGET), (PROTECT, TARGET), (PROTECT, "Airlock"), (RELEASE, TARGET)):
            raw = self.append(raw, label, target)
        raw = set_sequence_skippable(raw, f"{ROOM}|{HOTSPOT}|{VERB}", True)
        _, source = self.generated(raw)
        normal, override = source.split("} override {", maxsplit=1)
        self.assertIn("loadRoom(Reactor);", normal)
        self.assertNotIn("loadRoom(Reactor);", override)
        ops = {line.strip() for line in override.splitlines()}
        self.assertIn("unlockRoom(Reactor);", ops)
        self.assertIn("lockRoom(Airlock);", ops)
        self.assertNotIn("lockRoom(Reactor);", ops)

    def test_unknown_and_missing_target_are_rejected(self):
        for label in (PROTECT, RELEASE):
            for target in ("Unbekannt", None):
                with self.subTest(label=label, target=target), self.assertRaisesRegex(ValueError, "Raum"):
                    self.append(self.native, label, target)

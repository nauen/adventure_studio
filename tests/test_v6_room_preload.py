"""Normal Studio action prepares the Reactor without entering it."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable


ROOM, TARGET, HOTSPOT, VERB = "Service", "Reactor", "StatusPanel", "Pull"
LABEL = "Raum vorladen"


class V6RoomPreloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def append(self, target):
        return append_sequence_step(self.native, ROOM, HOTSPOT, VERB, LABEL, None, None, target, None)

    def test_select_roundtrip_and_emit_preload_without_room_entry(self):
        raw = self.append(TARGET)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        self.assertEqual(doc.rooms, parse_document(self.native).rooms)
        seq, = (seq for seq in doc.interaction_sequences
                if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, VERB))
        self.assertEqual(len(seq.steps), 1)
        room = next(room for room in doc.rooms if room.name == ROOM)
        source = scummc_room_source(room)
        emitted = inject_interaction_sequences(source, ROOM, (seq,), doc.actors, doc.costumes, room)
        self.assertEqual(emitted.count("loadRoom(Reactor);"), 1)
        for opcode in ("startRoom", "startRoomWithEgo", "setCameraAt", "panCameraTo"):
            self.assertEqual(emitted.count(f"{opcode}("), source.count(f"{opcode}("), opcode)

    def test_cannot_prepare_an_unknown_room(self):
        with self.assertRaisesRegex(ValueError, "Raum"):
            self.append("Unbekannt")

    def test_skip_does_not_run_optional_preload(self):
        doc = parse_document(set_sequence_skippable(self.append(TARGET), f"{ROOM}|{HOTSPOT}|{VERB}", True))
        seq, = (seq for seq in doc.interaction_sequences
                if (seq.room, seq.hotspot_id, seq.verb) == (ROOM, HOTSPOT, VERB))
        room = next(room for room in doc.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, (seq,),
                                               doc.actors, doc.costumes, room)
        self.assertEqual(emitted.count("loadRoom(Reactor);"), 1)

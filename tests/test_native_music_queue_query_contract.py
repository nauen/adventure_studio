"""Normal authoring contract for distinct v6 music queue observations."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
import test_native_queued_music as fixture

KEY = fixture.KEY
KIND = "Musikvormerkung als Spielwert speichern"
QUERIES = (
    ("Anzahl der Vormerkungen", "PendingCount", 0),
    ("Stück der ersten Vormerkung", "NextScore", 1),
    ("Marke der ersten Vormerkung", "NextMarker", 2),
)


class MusicQueueQueryContract(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NativeQueuedMusicContract.setUpClass()
        cls.raw = fixture.NativeQueuedMusicContract.raw

    def test_exact_native_answers_are_stored_instead_of_coercing_to_boolean(self):
        raw = self.raw
        for label, destination, _ in QUERIES:
            raw = append_sequence_step(raw, *KEY, KIND, label, None, "var:" + destination, None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        for i, (label, destination, _) in enumerate(QUERIES):
            self.assertEqual(sequence_step_fields(raw, "|".join(KEY), i)[:4],
                             (KIND, label, None, "var:" + destination))
        room = next(x for x in doc.rooms if x.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            after = 0
            for _, destination, opcode in QUERIES:
                command = text.index(f"imQueryQueue({opcode});", after)
                flush = text.index("soundKludge([-1]);", command)
                result = text.index(f"ASGameVar_{destination} = VAR_SOUNDRESULT;", flush)
                self.assertLess(command, flush)
                self.assertLess(flush, result)
                after = result

    def test_no_unknown_operation_can_fall_back_to_the_count(self):
        with self.assertRaisesRegex(ValueError, "Vormerkung|Musikabfrage"):
            append_sequence_step(self.raw, *KEY, KIND, "Nicht vorhanden", None, "var:PendingCount", None)

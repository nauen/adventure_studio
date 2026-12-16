"""Global scripts can be cached without starting or stopping their gameplay."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_room_cue, sequence_step_fields
from test_global_puzzle_routine import authored_diagnosis

ROOM, OBJECT, VERB = "Service", "StatusPanel", "Open"
KEY = f"{ROOM}|{OBJECT}|{VERB}"
CASES = (
    ("Hintergrundablauf vorladen", "loadScript"),
    ("Hintergrundablauf im Speicher halten", "lockScript"),
    ("Speicherschutz für Hintergrundablauf lösen", "unlockScript"),
    ("Hintergrundablauf zur Speicherfreigabe vormerken", "nukeScript"),
)


class V6ScriptCacheTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw, cls.cue = authored_diagnosis()

    def test_existing_gamewide_script_roundtrips_without_start_or_stop(self):
        raw = self.raw
        for label, _ in CASES:
            raw = append_sequence_step(raw, ROOM, OBJECT, VERB, label, None, None, self.cue, None)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        cue = next(c for c in doc.room_cues if c.id == self.cue)
        sequence = next(s for s in doc.interaction_sequences if (s.room, s.hotspot_id, s.verb) == (ROOM, OBJECT, VERB))
        room = next(r for r in doc.rooms if r.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, (sequence,),
                                               doc.actors, doc.costumes, room, room_cues=doc.room_cues)
        symbol = global_cue_symbol(cue)
        for index, (label, opcode) in enumerate(CASES):
            self.assertEqual(sequence_step_fields(reopened, KEY, index)[0:4], (label, None, None, self.cue))
            self.assertEqual(list(map(str.strip, emitted.splitlines())).count(f"{opcode}({symbol});"), 1)
        self.assertNotIn(f"{symbol}();", emitted)
        self.assertNotIn(f"stopScript({symbol});", emitted)

    def test_room_local_and_missing_cues_are_not_global_resources(self):
        raw, local = save_room_cue(self.raw, ROOM, None, "Lokaler Ablauf")
        for target in (local, "Missing"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "spielweiten Hintergrundablauf"):
                append_sequence_step(raw, ROOM, OBJECT, VERB, CASES[0][0], None, None, target, None)

"""RED: observe one MIDI player, independently of other room sounds."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
import test_native_named_music_tracks as fixture

KEY = fixture.KEY
STATUS = "Musikstatus als Spielwert speichern"
SCORE = "RescueSignal"


class NamedMusicStatusContract(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NamedMusicTrackTest.setUpClass()
        doc = parse_document(fixture.NamedMusicTrackTest.raw)
        existing = next(a for a in doc.music_assets if a.id == "EvacuationTheme")
        cls.raw = canonical_json(replace(doc, music_assets=(*doc.music_assets, MusicAsset(SCORE, existing.midi))))

    def sample(self, score):
        return append_sequence_step(self.raw, *KEY, STATUS, score, None, "var:Playback", None)

    def test_exact_status_query_is_flushed_before_storing_the_result(self):
        raw = self.sample(SCORE)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "|".join(KEY), 0)[:4],
                         (STATUS, SCORE, None, "var:Playback"))
        room = next(r for r in doc.rooms if r.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            query = text.index(f"imGetSoundStatus(ResRoom::ASMusic_{SCORE});")
            flush = text.index("soundKludge([-1]);", query)
            result = text.index("ASGameVar_Playback = VAR_SOUNDRESULT;", flush)
            self.assertLess(query, flush)
            self.assertLess(flush, result)
            self.assertNotIn("isSoundRunning(", text)

    def test_named_target_does_not_fall_back_to_the_ambient_score(self):
        with self.assertRaisesRegex(ValueError, "vorhandenes Musikstück"):
            self.sample("NotImported")

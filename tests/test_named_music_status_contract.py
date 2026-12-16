"""Observe one MIDI player, independently of other room sounds."""
from dataclasses import replace
from importlib.util import find_spec
from unittest import TestCase, skipUnless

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

    def test_skip_samples_after_pending_start_and_before_pending_stop(self):
        raw = append_sequence_step(self.raw, *KEY, "Musik starten", None, None, SCORE, None)
        raw = append_sequence_step(raw, *KEY, STATUS, SCORE, None, "var:Playback", None)
        raw = append_sequence_step(raw, *KEY, "Musik stoppen", None, None, SCORE, None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        room = next(r for r in doc.rooms if r.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            begin = f"imStartSound(ResRoom::ASMusic_{SCORE});"
            query = f"imGetSoundStatus(ResRoom::ASMusic_{SCORE});"
            stop = f"imStopSound(ResRoom::ASMusic_{SCORE});"
            self.assertLess(text.index(begin), text.index(query))
            self.assertLess(text.index(query), text.index(stop))
            self.assertEqual(text.count(begin), 1)
            self.assertEqual(text.count(query), 1)
            self.assertEqual(text.count(stop), 1)
        self.assertIn("ASCommittedSteps < 2", override)

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_show_and_reopen_music_and_destination(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x["id"] for x in app.config["components"]}
        raw = self.sample(SCORE)

        def as_form(name, *args):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            return dict(zip(dep["outputs"], app.fns[dep["id"]].fn(*args), strict=True))

        form = as_form("native_action_labels", STATUS, raw, KEY[0])
        self.assertEqual(form[ids["native-action-actor"]]["label"], "Musikstück")
        self.assertTrue(form[ids["native-action-actor"]]["visible"])
        self.assertIn("2 = wartet", form[ids["native-action-target"]]["label"])
        self.assertTrue(form[ids["native-action-target"]]["visible"])
        form = as_form("native_step_update", raw, "|".join(KEY), 0)
        self.assertEqual(form[ids["native-action-actor"]]["value"], SCORE)
        self.assertIn((SCORE, SCORE), form[ids["native-action-actor"]]["choices"])
        self.assertEqual(form[ids["native-action-target"]]["value"], "var:Playback")

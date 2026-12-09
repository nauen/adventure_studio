"""A shot can follow a chosen score instead of the always-assigned theme."""
from dataclasses import replace
from importlib.util import find_spec
from unittest import TestCase, skipUnless

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_music_loop import MUSIC_JUMP_KIND, MUSIC_RESUME_KIND, MUSIC_WAIT_KIND
from adventure_studio.scumm_project import MusicAsset, canonical_json, parse_document
from adventure_studio.studio_sequences import (append_sequence_step, sequence_step_fields,
                                               set_sequence_skippable)
from station_named_music_pcm import THEME, midi_track
import test_native_named_music_tracks as named_fixture

KEY = named_fixture.KEY

TRACK = "RescuePulse"


class NamedMusicPositionContract(TestCase):
    @classmethod
    def setUpClass(cls):
        named_fixture.NamedMusicTrackTest.setUpClass()
        doc = parse_document(named_fixture.NamedMusicTrackTest.raw)
        score = midi_track(THEME, 3)
        score = score[:12] + (960).to_bytes(2, "big") + score[14:]
        cls.raw = canonical_json(replace(doc, music_assets=(*doc.music_assets, MusicAsset(TRACK, score))))

    def add(self, raw, kind, beat=4, track=TRACK):
        return append_sequence_step(raw, *KEY, kind, None, None, track, beat)

    def source(self, raw):
        doc = parse_document(raw)
        room = next(r for r in doc.rooms if r.name == KEY[0])
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes, room,
                                            inventory_rooms=doc.rooms, music_assets=doc.music_assets)

    def test_wait_and_seek_read_the_chosen_score_not_the_ambient_music(self):
        raw = self.raw
        for kind in (MUSIC_WAIT_KIND, MUSIC_JUMP_KIND, MUSIC_RESUME_KIND):
            raw = self.add(raw, kind)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        for index, kind in enumerate((MUSIC_WAIT_KIND, MUSIC_JUMP_KIND, MUSIC_RESUME_KIND)):
            self.assertEqual(sequence_step_fields(raw, "|".join(KEY), index)[:5],
                             (kind, None, None, TRACK, 4))
        code = self.source(raw)
        target = f"ResRoom::ASMusic_{TRACK}"
        self.assertIn(f"sound {target};", code)
        self.assertIn(f"imPlayerGetParam({target}, 7, 0);", code)
        self.assertIn(f"imPlayerGetParam({target}, 8, 0);", code)
        self.assertIn(f"imPlayerJump({target}, 0, 7, 0);", code)
        self.assertIn(f"imPlayerScan({target}, 0, 7, 0);", code)
        self.assertNotIn("imPlayerGetParam(EvacuationTheme", code)

    def test_missing_target_is_not_silently_substituted(self):
        with self.assertRaisesRegex(ValueError, "Musikstück|Musikressource"):
            self.add(self.raw, MUSIC_WAIT_KIND, track="NotImported")

    def test_skip_neither_waits_on_the_other_track_nor_restarts_it(self):
        raw = self.add(self.raw, MUSIC_WAIT_KIND)
        raw = self.add(raw, MUSIC_RESUME_KIND)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        override = self.source(raw).split("} override {", 1)[1]
        self.assertNotIn("imPlayerGetParam(", override)
        self.assertNotIn("imStartSound(", override)
        self.assertIn(f"imPlayerScan(ResRoom::ASMusic_{TRACK}, 0, 7, 0);", override)

    def test_skip_commits_final_seek_per_score_in_order_but_not_for_stopped_layer(self):
        raw = self.add(self.raw, MUSIC_JUMP_KIND, beat=5, track=None)
        raw = self.add(raw, MUSIC_RESUME_KIND)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        normal, override = self.source(raw).split("} override {", 1)
        self.assertIn("ASMusicPositionDone = 1;", normal)
        self.assertIn("ASMusicPositionDone = 2;", normal)
        self.assertIn("imPlayerJump(EvacuationTheme, 0, 5, 0);", override)
        self.assertIn("if (ASMusicPositionDone < 2)", override)
        self.assertIn(f"imPlayerScan(ResRoom::ASMusic_{TRACK}, 0, 7, 0);", override)

        raw = append_sequence_step(raw, *KEY, "Musik stoppen", None, None, TRACK, None)
        override = self.source(raw).split("} override {", 1)[1]
        self.assertIn(f"imStopSound(ResRoom::ASMusic_{TRACK});", override)
        self.assertIn("imPlayerJump(EvacuationTheme, 0, 5, 0);", override)
        self.assertNotIn("imPlayerScan(", override)

    def test_legacy_room_action_does_not_add_a_target_to_existing_saves(self):
        import json
        raw = self.add(self.raw, MUSIC_WAIT_KIND, track=None)
        sequence, = [s for s in json.loads(raw)["interaction_sequences"]
                     if (s["room"], s["hotspot_id"], s["verb"]) == KEY]
        self.assertEqual(sequence["steps"][-1], {"operation": "wait", "type": "music_position", "beat": 4})

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_reopens_the_score_picker_for_wait_and_seek(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x["id"] for x in app.config["components"]}

        def handler(name):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        for kind in (MUSIC_WAIT_KIND, MUSIC_JUMP_KIND, MUSIC_RESUME_KIND):
            with self.subTest(kind=kind):
                raw = self.add(self.raw, kind)
                dep, labels = handler("native_action_labels")
                form = dict(zip(dep["outputs"], labels(kind, raw, KEY[0]), strict=True))
                self.assertEqual(form[ids["native-action-target"]]["label"], "Musikstück")
                self.assertTrue(form[ids["native-action-target"]]["visible"])
                dep, reopen = handler("native_step_update")
                form = dict(zip(dep["outputs"], reopen(raw, "|".join(KEY), 0), strict=True))
                picker = form[ids["native-action-target"]]
                self.assertEqual(picker["value"], TRACK)
                self.assertIn((f"Musikstück: {TRACK}", TRACK), picker["choices"])
                self.assertIn(("Raummusik (Standard)", None), picker["choices"])

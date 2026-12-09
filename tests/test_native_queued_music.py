"""One real MIDI cue queues its selected music without changing the saved asset."""
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences, named_music_bootstrap_assets
from adventure_studio.scumm_project import MusicAsset, canonical_json, export_document, parse_document
from adventure_studio.studio_midi_tracks import read_midi
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from station_music_marker_fixture import marker_score
import test_native_named_music_tracks as fixture
from adventure_studio.scumm_music_queue import plan_queued_music

KEY = fixture.KEY
KIND = "Musik für einen Schlag vormerken"
SOURCE, TARGET = "CueSource", "CueStart"


class NativeQueuedMusicContract(TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.NamedMusicTrackTest.setUpClass()
        doc = parse_document(fixture.NamedMusicTrackTest.raw)
        cls.source = marker_score(0)
        cls.raw = canonical_json(replace(doc, music_assets=(*doc.music_assets,
                                 MusicAsset(SOURCE, cls.source), MusicAsset(TARGET, marker_score(native=False)))))

    def add(self, raw, beat, source=SOURCE, target=TARGET):
        return append_sequence_step(raw, *KEY, KIND, source, None, target, beat)

    def test_selected_assets_marker_and_queue_survive_roundtrip_and_escape(self):
        raw = self.add(self.raw, 4)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "|".join(KEY), 0)[:5], (KIND, SOURCE, None, TARGET, 4))
        self.assertEqual(next(a.midi for a in doc.music_assets if a.id==SOURCE), self.source)
        with TemporaryDirectory() as work:
            export_document(doc, Path(work))
            output = (Path(work) / (SOURCE + ".mid")).read_bytes()
            unchanged = (Path(work) / (TARGET + ".mid")).read_bytes()
            self.assertEqual(unchanged, marker_score(native=False))
        events = read_midi(output).tracks[0].events
        inserted, = [e for e in events if e.tick == 3*480 and e.message.startswith(b"\xf0\x05\x7d\x40\x00")]
        self.assertIn(b"\xf0\x05\x7d\x40\x00\x00\xf7", [e.message for e in events])
        self.assertNotEqual(inserted.message[-2], 0)
        for e in read_midi(self.source).tracks[0].events:
            self.assertIn(e, events)
        room = next(x for x in doc.rooms if x.name == KEY[0])
        self.assertEqual(named_music_bootstrap_assets(doc.interaction_sequences, doc.rooms)["ASMusic_"+TARGET], TARGET)
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, room,
                                             inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        normal, override = case.split("} override {", 1)
        for text in (normal, override):
            load = text.index(f"loadSound(ResRoom::ASMusic_{TARGET});")
            trigger = text.index(f"imQueueTrigger(ResRoom::ASMusic_{SOURCE}, {inserted.message[-2]});")
            start = text.index(f"imQueueCommand(8, ResRoom::ASMusic_{TARGET}, 0, 0, 0, 0, 0);")
            close = text.index("imQueueCommand(-1, 0, 0, 0, 0, 0, 0);")
            self.assertTrue(load < trigger < start < close)
            self.assertNotIn("imStartSound(", text)
        self.assertIn("ASCommittedSteps < 1", override)

    def test_missing_source_and_unreachable_beat_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "vorhandenes Musikstück"):
            self.add(self.raw, 4, source="Wrong")
        with self.assertRaisesRegex(ValueError, "Schlag"):
            self.add(self.raw, 1000)

    def test_multiple_uses_share_the_same_marker_without_reordering_the_asset(self):
        raw = self.add(self.add(self.add(self.raw, 4), 6), 4)
        doc = parse_document(raw)
        marks, files = plan_queued_music(doc.interaction_sequences, tuple(reversed(doc.music_assets)))
        self.assertEqual(len(marks), 2)
        self.assertEqual((marks, files), plan_queued_music(doc.interaction_sequences, doc.music_assets))
        self.assertEqual(len({*marks.values(), 0}), 3)
        score = read_midi(files[SOURCE])
        self.assertEqual(score.tracks[0].events[-1], read_midi(self.source).tracks[0].events[-1])

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_show_and_reopen_source_destination_and_beat(self):
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        ids = {x["props"].get("elem_id"): x["id"] for x in app.config["components"]}
        raw = self.add(self.raw, 4)

        def as_form(name, *args):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            return dict(zip(dep["outputs"], app.fns[dep["id"]].fn(*args), strict=True))

        form = as_form("native_action_labels", KIND, raw, KEY[0])
        self.assertEqual(form[ids["native-action-actor"]]["label"], "Stück, das den Schlag vorgibt")
        self.assertEqual(form[ids["native-action-target"]]["label"], "Zu startendes Musikstück")
        for field in ("native-action-actor", "native-action-target", "native-action-amount"):
            self.assertTrue(form[ids[field]]["visible"])
        form = as_form("native_step_update", raw, "|".join(KEY), 0)
        self.assertEqual(form[ids["native-action-actor"]]["value"], SOURCE)
        self.assertEqual(form[ids["native-action-target"]]["value"], TARGET)
        self.assertEqual(form[ids["native-action-amount"]], 4)

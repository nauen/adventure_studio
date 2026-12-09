"""Contract: select a second music asset without replacing the room theme."""
from dataclasses import replace
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences, install_named_music_resources, named_music_bootstrap_assets
from adventure_studio.scumm_project import MUSIC_LEVEL_KIND, MusicAsset, canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, import_room_music,
                                               sequence_step_fields, set_sequence_skippable)
from examples.build_station import EXAMPLE, author_project

KEY = ("Airlock", "EvacuationPanel", "Pull")
LAYER = "ExtraSignal"


class NamedMusicTrackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(cls.raw)
        cls.theme = next(a for a in doc.music_assets if a.id == "EvacuationTheme")
        cls.two = canonical_json(replace(doc, music_assets=(*doc.music_assets, MusicAsset(LAYER, cls.theme.midi))))

    def test_import_music_as_selectable_asset_keeps_room_theme(self):
        with TemporaryDirectory() as work:
            example = Path(work) / "layer.mid"
            example.write_bytes(self.theme.midi)
            added = import_room_music(self.raw, KEY[0], LAYER, example, assign=False)
        doc = parse_document(added)
        self.assertIn(LAYER, {asset.id for asset in doc.music_assets})
        self.assertEqual(next(room for room in doc.rooms if room.name == KEY[0]).music_id, self.theme.id)

    def test_named_target_roundtrip_and_skip_dont_touch_room_theme(self):
        def step(raw, kind, value=None, *, x=None):
            return append_sequence_step(raw, *KEY, kind, None, None, LAYER, value, x=x)
        raw = step(self.two, "Musik starten")
        raw = step(raw, MUSIC_LEVEL_KIND, 40, x=0)
        raw = append_sequence_step(raw, *KEY, "Warten", None, None, None, 2)
        raw = step(raw, "Musik stoppen")
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        for index, kind in ((0, "Musik starten"), (1, MUSIC_LEVEL_KIND), (3, "Musik stoppen")):
            self.assertEqual(sequence_step_fields(raw, "|".join(KEY), index)[:4], (kind, None, None, LAYER))
        room = next(room for room in doc.rooms if room.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        self.assertIn("loadSound(ResRoom::ASMusic_ExtraSignal); imStartSound(ResRoom::ASMusic_ExtraSignal);", case)
        self.assertRegex(case, r"imPlayerSetVolume\(\s*ResRoom::ASMusic_ExtraSignal\s*,\s*51\s*\)")
        self.assertRegex(case, r"imStopSound\(\s*ResRoom::ASMusic_ExtraSignal\s*\)")
        self.assertRegex(case.split("} override {", 1)[1], r"imStopSound\(\s*ResRoom::ASMusic_ExtraSignal\s*\)")
        self.assertNotRegex(case, r"(startMusic|stopMusic|imStopAllSounds)\(")
        self.assertNotIn(self.theme.id, case)

    def test_missing_track_is_rejected_not_silently_converted_to_ambient_music(self):
        with self.assertRaisesRegex(ValueError, "Musikstück|Musikressource"):
            append_sequence_step(self.two, *KEY, "Musik starten", None, None, "NotImported", None)

    def test_explicit_asset_registers_only_once_in_bootstrap_and_legacy_stays_byte_exact(self):
        raw = append_sequence_step(self.two, *KEY, "Musik starten", None, None, LAYER, None)
        raw = append_sequence_step(raw, *KEY, "Musik stoppen", None, None, LAYER, None)
        raw = append_sequence_step(raw, *KEY, "Musik starten", None, None, None, None)
        doc = parse_document(raw)
        source = 'room ResRoom {\n    cost egoCost = "devil.cost";\n}'
        assets = named_music_bootstrap_assets(doc.interaction_sequences, doc.rooms)
        self.assertEqual(assets, {"ASMusic_ExtraSignal": LAYER})
        emitted = install_named_music_resources(source, assets)
        self.assertEqual(emitted.count('sound ASMusic_ExtraSignal = "ASMusic_ExtraSignal.soun";'), 1)
        self.assertNotIn("EvacuationTheme.soun", emitted)
        import json
        seq, = [s for s in json.loads(raw)["interaction_sequences"]
                if (s["room"], s["hotspot_id"], s["verb"]) == KEY]
        self.assertEqual(seq["steps"][-1], {"operation": "start", "type": "music_cue"})

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_ordinary_form_has_optional_song_picker_and_preserves_choice(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x for x in app.config["components"]}
        self.assertIn("native-music-layer", ids)

        def handler(name):
            dep, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == name]
            return dep, app.fns[dep["id"]].fn

        for kind in ("Musik starten", "Musik stoppen", MUSIC_LEVEL_KIND):
            with self.subTest(kind=kind):
                binding, labels = handler("native_action_labels")
                form = dict(zip(binding["outputs"], labels(kind, self.two, KEY[0]), strict=True))
                target = form[ids["native-action-target"]["id"]]
                self.assertEqual(target["label"], "Musikstück")
                self.assertTrue(target["visible"])
                _, options = handler("refresh_action_target_options")
                choices = options(self.two, KEY[0], kind, None)["choices"]
                default = "Alle Töne (bisheriger Stopp)" if kind == "Musik stoppen" else "Raummusik (Standard)"
                self.assertIn((default, None), choices)
                self.assertIn((f"Musikstück: {LAYER}", LAYER), choices)
                self.assertIn((f"Musikstück: {self.theme.id}", self.theme.id), choices)

        raw = append_sequence_step(self.two, *KEY, MUSIC_LEVEL_KIND, None, None, LAYER, 40, x=0)
        dep, reopen = handler("native_step_update")
        form = dict(zip(dep["outputs"], reopen(raw, "|".join(KEY), 0), strict=True))
        self.assertEqual(form[ids["native-action-target"]["id"]]["value"], LAYER)

    def test_existing_global_stop_clears_preceding_named_start_on_escape(self):
        raw = append_sequence_step(self.two, *KEY, "Musik starten", None, None, LAYER, None)
        raw = append_sequence_step(raw, *KEY, "Musik stoppen", None, None, None, None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        self.assertIn("imStartSound(ResRoom::ASMusic_ExtraSignal);", case)
        override = case.split("} override {", 1)[1]
        self.assertIn("stopMusic();", override)
        self.assertNotIn("imStartSound", override)

    def test_named_asset_is_staged_where_compiler_loads_bootstrap_resources(self):
        from adventure_studio.scumm_project import InteractionSequence, MusicCueStep, export_document
        from adventure_studio.scumm_toolchain import compile_story_game
        from adventure_studio.story_document import build_story_document
        from test_scumm_toolchain import EXAMPLE as MINI, fake_upstream

        with TemporaryDirectory() as work:
            root = Path(work)
            build, upstream = root / "build", root / "scummc"
            resources = build / "resources"
            build_story_document(MINI.read_text(), build)
            doc = parse_document((build / "project.json").read_text())
            doc = replace(doc, music_assets=(MusicAsset(LAYER, self.theme.midi),),
                          interaction_sequences=(InteractionSequence("Harbor", "Key", "Close",
                                                                    (MusicCueStep("start", LAYER),)),))
            export_document(doc, resources)
            (build / "project.json").write_text(canonical_json(doc))
            fake_upstream(upstream)
            (upstream / "soun").touch(mode=0o755)
            road = upstream / "examples" / "road"
            common = road / "common.scc"
            common.write_text(common.read_text().replace("    // the inventory icons",
                                                        '    cost egoCost = "devil.cost";\n    // the inventory icons'))

            def fake_run(args, **_):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                elif target.name == "bootstrap.roobj":
                    lookup = Path(args[args.index("-R") + 1])
                    self.assertEqual((lookup / "ASMusic_ExtraSignal.soun").read_bytes(), b"compiled")
                    self.assertIn('sound ASMusic_ExtraSignal = "ASMusic_ExtraSignal.soun";',
                                  (resources / "bootstrap.scc").read_text())
                    target.write_bytes(b"compiled")
                else:
                    target.write_bytes(b"compiled")

            compile_story_game(build, upstream, root / "game", runner=fake_run)

    def test_explicit_stop_of_the_room_track_is_cleared_by_a_later_room_start_on_escape(self):
        raw = append_sequence_step(self.two, *KEY, "Musik stoppen", None, None, self.theme.id, None)
        raw = append_sequence_step(raw, *KEY, "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, *KEY, "Musik starten", None, None, None, None)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        self.assertIn("imStopSound(EvacuationTheme);", case)
        override = case.split("} override {", 1)[1]
        self.assertIn("startMusic(EvacuationTheme);", override)
        self.assertNotIn("imStopSound(EvacuationTheme);", override)

    def test_room_gain_edit_and_named_start_agree_on_the_same_player_after_escape(self):
        raw = append_sequence_step(self.two, *KEY, "Musik starten", None, None, self.theme.id, None)
        raw = append_sequence_step(raw, *KEY, MUSIC_LEVEL_KIND, None, None, self.theme.id, 40, x=0)
        raw = append_sequence_step(raw, *KEY, MUSIC_LEVEL_KIND, None, None, None, 65, x=0)
        raw = set_sequence_skippable(raw, "|".join(KEY), True)
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == KEY[0])
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        case = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        override = case.split("} override {", 1)[1]
        self.assertIn("imPlayerFade(EvacuationTheme, 83, 0);", override)
        self.assertLess(override.index("imStartSound(EvacuationTheme)"), override.index("imPlayerFade(EvacuationTheme"))
        self.assertNotIn("imPlayerSetVolume(EvacuationTheme, 51);", override)

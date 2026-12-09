"""No ScummC download required: validate exact toolchain boundaries."""

import hashlib
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from adventure_studio.scumm_toolchain import compile_story_game, main, _voice_charset
from adventure_studio.scumm_bootstrap import inject_language_keys, inject_multilingual_charset
from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json, parse_catalog
from adventure_studio.story_document import build_story_document
from adventure_studio.scumm_project import (parse_document, canonical_json, SoundAsset,
                                            InteractionSequence, VoiceLineStep, VoiceVariant)
from adventure_studio.story_localization import story_text_inventory


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "mini_story.json"


def fake_upstream(path: Path):
    road = path / "examples" / "road"
    road.mkdir(parents=True)
    (road / "common.scc").write_text(
        "room Road;\nloadRoom(Road);\nlockRoom(Road);\nstartRoom(Road);\n"
        "room ResRoom {\n    // the inventory icons\n}\n", encoding="utf-8")
    (road / "common.sch").write_text(
        "room ResRoom {\n    // Inventory objects\n}\n", encoding="utf-8")
    for name in ("scc", "sld"):
        tool = path / name
        tool.write_text("fake executable", encoding="utf-8")
        tool.chmod(0o755)


class ToolchainTests(unittest.TestCase):
    def test_story_and_spoken_voice_share_one_language_catalog_and_charset(self):
        from adventure_studio.localization import charset_plan
        from adventure_studio.scumm_voc_fixture import original_voc_effect

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            document = parse_document((root / "build" / "project.json").read_text(encoding="utf-8"))
            document = replace(document, sound_assets=(
                SoundAsset("EnglishLine", "Harbor", original_voc_effect()),
                SoundAsset("GermanLine", "Harbor", original_voc_effect(330))),
                interaction_sequences=(InteractionSequence("Harbor", "Key", "Close", (
                    VoiceLineStep("EnglishLine", "The key rattles.", variants=(
                        VoiceVariant("de", "GermanLine", "Der Schlüssel klirrt."),)),)),))
            resources = root / "build" / "resources"
            (root / "build" / "project.json").write_text(canonical_json(document), encoding="utf-8")
            for asset in document.sound_assets:
                (resources / f"{asset.id}.voc").write_bytes(asset.voc)
            fake_upstream(root / "scummc")
            upstream = root / "scummc"
            (upstream / "soun").write_text("fake executable", encoding="utf-8")
            (upstream / "soun").chmod(0o755)
            road = upstream / "examples" / "road"
            (road / "common.scc").write_text(
                (road / "common.scc").read_text(encoding="utf-8").replace(
                    "room ResRoom {", 'chset chtest = "vera.char";\n'
                    'chset dialogCharset = "vera-small.char";\n'
                    "script keyboardHandler(int key) {\n        switch(key) {\n        }\n    }\n"
                    "        setupActors();\nroom ResRoom {"), encoding="utf-8")
            (road / "common.sch").write_text(
                (road / "common.sch").read_text(encoding="utf-8") + "// Dialog string list\n",
                encoding="utf-8")
            languages = ("cs", "da", "de", "en", "es", "fi", "fr", "it", "nl", "sv")
            lines = tuple(LocalizedLine(key, tuple(
                (language, "Tür" if language == "de" and key.endswith(".label") else value)
                for language in languages))
                for key, value in story_text_inventory(document).items())
            story_catalog = LanguageCatalog("en", languages, lines)
            with self.assertRaisesRegex(ValueError, "absent from story translation package"):
                _voice_charset(replace(document, interaction_sequences=(replace(
                    document.interaction_sequences[0], steps=(VoiceLineStep(
                        "EnglishLine", "The key rattles.", variants=(VoiceVariant(
                            "pt", "GermanLine", "La clé tinte."),)),)),)),
                    resources, upstream, story_catalog)
            with self.assertRaisesRegex(ValueError, "differs from default voice language"):
                _voice_charset(document, resources, upstream,
                               replace(story_catalog, source_language="de"))
            canonical = canonical_catalog_json(story_catalog)
            (resources / "language-catalog.json").write_text(canonical, encoding="utf-8")

            def fake_font(catalog_source, _latin, _cjk, _tool, target):
                from adventure_studio.localization import parse_catalog
                combined = parse_catalog(catalog_source)
                plan = charset_plan(combined)
                slots = 128 + len(plan.extra_glyphs)
                data = bytearray(33 + 4 * slots + 1)
                data[:4] = b"CHAR"
                data[4:8] = len(data).to_bytes(4, "big")
                data[31:33] = slots.to_bytes(2, "little")
                for code in [*range(32, 127), *(number for _, number in plan.extra_glyphs)]:
                    data[33 + 4 * code:37 + 4 * code] = (33 + 4 * slots).to_bytes(4, "little")
                target.joinpath("multilingual-font.char").write_bytes(data)
                target.joinpath("language-catalog.json").write_text(catalog_source, encoding="utf-8")
                expected = {f"{code:02X}": chr(code) for code in range(32, 127)}
                expected.update({f"{number:02X}": glyph for glyph, number in plan.extra_glyphs})
                target.joinpath("language-package.json").write_text(json.dumps({
                    "format_version": 1, "languages": list(combined.languages),
                    "catalog_sha256": hashlib.sha256(catalog_source.encode()).hexdigest(),
                    "char_sha256": hashlib.sha256(data).hexdigest(), "glyph_map": expected}),
                    encoding="utf-8")

            with patch("adventure_studio.scumm_language_package.build_language_package", fake_font):
                fake_font(canonical, None, None, None, resources)
                (upstream / "char").write_text("fake executable", encoding="utf-8")
                (upstream / "char").chmod(0o755)
                def fake_run(args, **kwargs):
                    target = Path(args[args.index("-o") + 1])
                    if args[0].endswith("/sld"):
                        target.with_suffix(".000").write_bytes(b"index")
                        target.with_suffix(".001").write_bytes(b"data")
                    else:
                        target.write_bytes(b"compiled")
                with patch.dict("os.environ", {"ADVENTURE_STUDIO_LATIN_FONT": __file__}), patch(
                    "adventure_studio.scumm_toolchain.inject_screen_language_verbs",
                    side_effect=lambda source, header, catalog: (source, header)
                ):
                    compile_story_game(root / "build", upstream, root / "game",
                                       runner=fake_run, localize_story=True)
            combined = parse_catalog((resources / "language-catalog.json").read_text(encoding="utf-8"))
            self.assertEqual(combined.languages, languages)
            self.assertEqual(len(combined.lines), len(story_catalog.lines) + 1)
            self.assertEqual(dict(combined.lines[-1].translations)["nl"], "The key rattles.")
            self.assertIn("Schlüssel", dict(combined.lines[-1].translations)["de"])
            self.assertIn("GameLanguage == 25701", (resources / "Harbor.scc").read_text(encoding="utf-8"))
            self.assertIn("GermanLine", (resources / "Harbor.scc").read_text(encoding="utf-8"))
            self.assertIn("GameLanguage", (resources / "bootstrap.scc").read_text(encoding="utf-8"))

    def test_stock_font_probe_requires_localized_story(self):
        argv = ["scumm_toolchain", "story", "scummc", "output", "--stock-fonts-probe"]
        with patch("sys.argv", argv), patch("builtins.print"):
            self.assertEqual(main(), 2)

    def test_stock_font_probe_is_explicit_and_passed_to_compiler(self):
        argv = ["scumm_toolchain", "story", "scummc", "output",
                "--localize-story", "--stock-fonts-probe"]
        with patch("sys.argv", argv), patch(
            "adventure_studio.scumm_toolchain.compile_story_game", return_value=Path("output")
        ) as compile_mock, patch("builtins.print"):
            self.assertEqual(main(), 0)
        self.assertTrue(compile_mock.call_args.kwargs["stock_fonts_probe"])
        self.assertTrue(compile_mock.call_args.kwargs["localize_story"])

    def test_language_keyboard_selection_is_global_and_byte_encoded(self):
        catalog = parse_catalog('{"format_version":1,"source_language":"de",'
            '"languages":["de","ja","pl"],"lines":[{"id":"hello",'
            '"translations":{"de":"Grüße","ja":"扉","pl":"Cześć"}}]}')
        source = ('script keyboardHandler(int key) {\n        switch(key) {\n'
                  "        case 'q':\n            shutdown();\n            break;\n        }\n    }\n"
                  '        setupActors();')
        result, header = inject_language_keys(source, '// Dialog string list', catalog)
        self.assertEqual(header.count('int GameLanguage;'), 1)
        self.assertIn("case '1':", result)
        self.assertIn("case '2':", result)
        self.assertIn("case '3':", result)
        self.assertIn('GameLanguage = 25701;', result)  # de, stable ISO pair
        self.assertIn('GameLanguage = 27233;', result)  # ja
        self.assertIn('\\x80', result)
        self.assertNotIn('Grüße', result)

    def test_custom_font_replaces_both_dialogue_fonts_not_gui(self):
        example = ('chset chset1 @ 1 = "vera-gui.char";\n'
                   'chset chtest = "vera.char";\n'
                   'chset dialogCharset = "vera-small.char";\n')
        changed = inject_multilingual_charset(example)
        self.assertIn('chset chset1 @ 1 = "vera-gui.char";', changed)
        self.assertEqual(changed.count('"multilingual-font.char"'), 2)
        self.assertNotIn('"vera-small.char"', changed)
        self.assertEqual(inject_multilingual_charset(example), changed)
        with self.assertRaisesRegex(ValueError, "Unexpected upstream charset layout"):
            inject_multilingual_charset('chset chtest = "vera.char";')

    def test_custom_font_is_validated_and_copied_before_compilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            fake_upstream(root / "scummc")
            road = root / "scummc" / "examples" / "road"
            source = (road / "common.scc").read_text(encoding="utf-8")
            (road / "common.scc").write_text(source.replace(
                "room ResRoom {", 'chset chtest = "vera.char";\n'
                'chset dialogCharset = "vera-small.char";\nroom ResRoom {'), encoding="utf-8")
            font = root / "build" / "resources" / "multilingual-font.char"
            font.write_bytes(b"not a CHAR")
            with self.assertRaisesRegex(ValueError, "valid CHAR block"):
                compile_story_game(root / "build", root / "scummc", root / "game")
            self.assertFalse((road / "multilingual-font.char").exists())

            slots = 127
            data = bytearray(33 + 4 * slots + 1)
            data[:4] = b"CHAR"
            data[4:8] = len(data).to_bytes(4, "big")
            data[31:33] = slots.to_bytes(2, "little")
            for code in range(32, 127):
                data[33 + 4 * code:37 + 4 * code] = (33 + 4 * slots).to_bytes(4, "little")
            font.write_bytes(data)
            package = font.with_name("language-package.json")
            package.write_text('{"format_version":1,"char_sha256":"wrong"}')
            with self.assertRaisesRegex(ValueError, "Language package checksum mismatch"):
                compile_story_game(root / "build", root / "scummc", root / "game")
            package.unlink()
            calls = []

            def fake_run(args, **kwargs):
                calls.append(args)
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"compiled")

            compile_story_game(root / "build", root / "scummc", root / "game", runner=fake_run)
            self.assertEqual((road / "multilingual-font.char").read_bytes(), data)
            bootstrap = (root / "build" / "resources" / "bootstrap.scc").read_text(encoding="utf-8")
            self.assertEqual(bootstrap.count('"multilingual-font.char"'), 2)
            self.assertEqual(len(calls), 4)

    def test_opt_in_story_localization_is_gated_and_generates_scumm_branches(self):
        from adventure_studio.story import Puzzle
        from adventure_studio.story_document import parse_story_document, canonical_story_json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
            story = replace(story, puzzles=(replace(story.puzzles[0], requires=()),
                                            Puzzle("Inspect", "Inspect the lock.", "Cellar", ("Key",))))
            build_story_document(canonical_story_json(story), root / "build")
            fake_upstream(root / "scummc")
            resources = root / "build" / "resources"
            with self.assertRaisesRegex(ValueError, "verified language package"):
                compile_story_game(root / "build", root / "scummc", root / "game",
                                   localize_story=True)
            with self.assertRaisesRegex(ValueError, "require --localize-story"):
                compile_story_game(root / "build", root / "scummc", root / "game",
                                   graphical_language_buttons=True)

            road = root / "scummc" / "examples" / "road"
            source = (road / "common.scc").read_text(encoding="utf-8")
            source = source.replace(
                "room ResRoom {",
                'chset chtest = "vera.char";\n'
                'chset dialogCharset = "vera-small.char";\n'
                'script keyboardHandler(int key) {\n        switch(key) {\n        }\n    }\n'
                '        setupActors();\nroom ResRoom {',
            )
            (road / "common.scc").write_text(source, encoding="utf-8")
            with (road / "common.sch").open("a", encoding="utf-8") as header:
                header.write("// Dialog string list\n")

            document = parse_document((root / "build" / "project.json").read_text(encoding="utf-8"))
            lines = tuple(LocalizedLine(key, (("de", value), ("en", value)))
                          for key, value in story_text_inventory(document).items())
            catalog = LanguageCatalog("en", ("de", "en"), lines)
            canonical = canonical_catalog_json(catalog)
            (resources / "language-catalog.json").write_text(canonical, encoding="utf-8")
            slots = 127
            font_bytes = bytearray(33 + 4 * slots + 1)
            font_bytes[:4] = b"CHAR"
            font_bytes[4:8] = len(font_bytes).to_bytes(4, "big")
            font_bytes[31:33] = slots.to_bytes(2, "little")
            for code in range(32, 127):
                font_bytes[33 + 4 * code:37 + 4 * code] = (33 + 4 * slots).to_bytes(4, "little")
            (resources / "multilingual-font.char").write_bytes(font_bytes)
            manifest = {
                "format_version": 1, "languages": ["de", "en"],
                "catalog_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                "char_sha256": hashlib.sha256(font_bytes).hexdigest(),
                "glyph_map": {f"{code:02X}": chr(code) for code in range(32, 127)},
            }
            (resources / "language-package.json").write_text(json.dumps(manifest), encoding="utf-8")

            def fake_run(args, **kwargs):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"compiled")

            compile_story_game(root / "build", root / "scummc", root / "game",
                               runner=fake_run, localize_story=True)
            localized = (resources / "Harbor.scc").read_text(encoding="utf-8")
            self.assertIn("GameLanguage ==", localized)
            self.assertIn("/* de */", localized)
            self.assertIn("/* en */", localized)
            self.assertIn("case Preposition:", localized)
            cellar = (resources / "Cellar.scc").read_text(encoding="utf-8")
            self.assertIn("object Harbor::Key;", cellar)
            self.assertIn("if(objB == Harbor::Key && getObjectOwner(Harbor::Key) == VAR_EGO)", cellar)
            self.assertTrue((root / "game" / "tentacle.001").is_file())
            compile_story_game(root / "build", root / "scummc", root / "game",
                               runner=fake_run, localize_story=True,
                               graphical_language_buttons=True)
            self.assertIn("object LangDe {",
                          (resources / "Harbor.scc").read_text(encoding="utf-8"))
            self.assertTrue((resources / "HarborLangDe.bmp").is_file())
            self.assertTrue((resources / "CellarLangEnActive.bmp").is_file())

    def test_room_compiler_error_names_missing_object_without_private_staging_path(self):
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            fake_upstream(root / "scummc")

            def reject(args, **kwargs):
                self.assertEqual(kwargs.get("stderr"), subprocess.PIPE)
                self.assertTrue(kwargs.get("text"))
                raise subprocess.CalledProcessError(
                    1, args, stderr=f"{args[-1]}:63: Door2 is not a declared resource.\n")

            with self.assertRaises(RuntimeError) as failure:
                compile_story_game(root / "build", root / "scummc", root / "game", runner=reject)
            self.assertIn("Harbor:63", str(failure.exception))
            self.assertIn("Door2", str(failure.exception))
            self.assertNotIn(tmp, str(failure.exception))
            self.assertFalse((root / "game").exists())

    def test_story_names_determine_compiler_inputs_and_linker_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            fake_upstream(root / "scummc")
            calls = []

            def fake_run(args, **kwargs):
                calls.append((args, kwargs))
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"compiled")

            output = compile_story_game(root / "build", root / "scummc", root / "game", runner=fake_run)
            self.assertEqual(len(calls), 4)
            self.assertIn("Harbor.scc", calls[0][0][-1])
            self.assertIn("Cellar.scc", calls[1][0][-1])
            self.assertIn("bootstrap.scc", calls[2][0][-1])
            self.assertTrue(calls[3][0][0].endswith("/sld"))
            self.assertTrue((output / "tentacle.000").is_file())
            self.assertTrue((output / "game-goal.json").is_file())
            self.assertTrue((root / "scummc" / "examples" / "road" / "Inv_Key.bmp").is_file())

    def test_stale_native_outputs_cannot_pass_as_a_fresh_compile(self):
        for stage in ("Harbor.roobj", "bootstrap.roobj", "tentacle.001"):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
                fake_upstream(root / "scummc")
                resources = root / "build" / "resources"
                for name in ("Harbor.roobj", "bootstrap.roobj"):
                    (resources / name).write_bytes(b"old object")
                output = root / "game"
                output.mkdir()
                previous = {"tentacle.000": b"old index", "tentacle.001": b"old data",
                            "game-goal.json": b"old manifest"}
                for name, payload in previous.items():
                    (output / name).write_bytes(payload)

                def incomplete_runner(args, **kwargs):
                    target = Path(args[args.index("-o") + 1])
                    if args[0].endswith("/sld"):
                        target.with_suffix(".000").write_bytes(b"new index")
                        if stage != "tentacle.001":
                            target.with_suffix(".001").write_bytes(b"new data")
                    elif target.name != stage:
                        target.write_bytes(b"new object")

                with self.assertRaises(RuntimeError):
                    compile_story_game(root / "build", root / "scummc", output,
                                       runner=incomplete_runner)
                self.assertEqual({name: (output / name).read_bytes() for name in previous},
                                 previous)

    def test_stale_sound_resource_does_not_mask_missing_soun_output(self):
        from adventure_studio.scumm_voc_fixture import original_voc_effect
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            project = root / "build" / "project.json"
            resources = root / "build" / "resources"
            payload = original_voc_effect()
            document = replace(parse_document(project.read_text(encoding="utf-8")),
                               sound_assets=(SoundAsset("Bell", "Harbor", payload),))
            project.write_text(canonical_json(document), encoding="utf-8")
            (resources / "Bell.voc").write_bytes(payload)
            (resources / "Bell.soun").write_bytes(b"old sound")
            fake_upstream(root / "scummc")
            tool = root / "scummc" / "soun"
            tool.write_text("fake executable", encoding="utf-8")
            tool.chmod(0o755)
            calls = []

            def missing_sound_output(args, **kwargs):
                calls.append(args)

            with self.assertRaisesRegex(RuntimeError, "did not produce native VOC"):
                compile_story_game(root / "build", root / "scummc", root / "game",
                                   runner=missing_sound_output)
            self.assertEqual(len(calls), 1)
            self.assertFalse((resources / "Bell.soun").exists())
            self.assertFalse((root / "game").exists())

    def test_successful_rebuild_replaces_all_linked_outputs_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            fake_upstream(root / "scummc")
            output = root / "game"
            output.mkdir()
            for name in ("tentacle.000", "tentacle.001", "game-goal.json"):
                (output / name).write_bytes(b"old")

            def complete_runner(args, **kwargs):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"new index")
                    target.with_suffix(".001").write_bytes(b"new data")
                else:
                    target.write_bytes(b"new object")

            compile_story_game(root / "build", root / "scummc", output, runner=complete_runner)
            self.assertEqual((output / "tentacle.000").read_bytes(), b"new index")
            self.assertEqual((output / "tentacle.001").read_bytes(), b"new data")
            self.assertEqual((output / "game-goal.json").read_bytes(),
                             (root / "build" / "resources" / "game-goal.json").read_bytes())

    def test_corrupt_inventory_manifest_is_rejected_before_compilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), root / "build")
            fake_upstream(root / "scummc")
            (root / "build" / "resources" / "inventory-ids.txt").write_text("Injected\n")
            with self.assertRaisesRegex(ValueError, "Inventory manifest"):
                compile_story_game(root / "build", root / "scummc", root / "game")
            self.assertFalse((root / "game").exists())


if __name__ == "__main__":
    unittest.main()


import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from adventure_studio.studio_export import export_playable
from adventure_studio.story_document import parse_story_document
from test_scumm_toolchain import fake_upstream


SAMPLE = (Path(__file__).resolve().parents[1] / "examples/mini_story.json").read_text(encoding="utf-8")


class StudioExportTests(unittest.TestCase):
    def test_reproducible_playable_zip_and_unmodified_upstream(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake_upstream(root / "scummc")
            calls = []

            def fake_runner(args, **kwargs):
                calls.append(args)
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"compiled")

            first = export_playable(SAMPLE, root / "scummc", root / "first.zip", fake_runner)
            second = export_playable(SAMPLE, root / "scummc", root / "second.zip", fake_runner)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(len(calls), 8)
            self.assertFalse((root / "scummc/examples/road/Inv_Key.bmp").exists())
            with ZipFile(first) as archive:
                self.assertEqual(sorted(archive.namelist()),
                                 ["README.txt", "story.json", "tentacle.000", "tentacle.001"])
                self.assertEqual(parse_story_document(archive.read("story.json").decode("utf-8")),
                                 parse_story_document(SAMPLE))

    def test_translation_catalog_without_voice_enables_a_visible_language_choice(self):
        from unittest.mock import patch
        from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
        from adventure_studio.studio_export import export_native_project
        from adventure_studio.studio_sequences import compose_story_project

        native = compose_story_project(SAMPLE)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake_upstream(root / "scummc")
            (root / "scummc" / "char").touch(mode=0o755)
            cases = ((("en",), False), (("de", "en"), True),
                     (("de", "en", "es", "fr", "it"), True),
                     (("de", "en", "es", "fr", "it", "pl"), True),
                     (("cs", "da", "de", "en", "es", "fi", "fr", "hu", "it", "nl"), True))
            for languages, use_screen in cases:
                with self.subTest(languages=languages):
                    catalog = canonical_catalog_json(LanguageCatalog("en", languages, (
                        LocalizedLine("text", tuple((tag, "Caption") for tag in languages)),)))
                    with patch("adventure_studio.scumm_language_package.build_language_package"), patch(
                        "adventure_studio.studio_export.compile_story_game"
                    ) as compile_mock, patch("adventure_studio.studio_export._publish_game_zip"):
                        export_native_project(native, root / "scummc", root / "game.zip",
                                              story_raw=SAMPLE, language_catalog_raw=catalog)
                    self.assertTrue(compile_mock.call_args.kwargs["localize_story"])
                    self.assertEqual(compile_mock.call_args.kwargs.get("screen_language_gui", False), use_screen)

    def test_packaging_keeps_the_exact_optional_voice_bytes(self):
        from adventure_studio.studio_export import _publish_game_zip
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            out = path / "playable.zip"
            for name in ("tentacle.000", "tentacle.001"):
                (path / name).write_bytes(name.encode("ascii"))
            # The compiler/staging validation owns VCTL validation; the ZIP
            # publisher must preserve the already validated native bytes.
            voice = bytes.fromhex("534f5520000000005643544c0000000e002a005e008f")
            (path / "tentacle.sou").write_bytes(voice)
            _publish_game_zip(path, "project.json", "{}", "Studio", out)
            with ZipFile(out) as result:
                self.assertEqual(result.read("tentacle.sou"), voice)

    def test_native_zip_keeps_compiler_goal_manifest_with_exported_project(self):
        import json
        from adventure_studio.studio_export import export_native_project
        from adventure_studio.studio_sequences import compose_story_project
        from adventure_studio.scumm_project import parse_document
        raw = compose_story_project(SAMPLE)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake_upstream(root / "scummc")

            def fake_runner(args, **kwargs):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"compiled")

            first = export_native_project(raw, root / "scummc", root / "first.zip",
                                          fake_runner, story_raw=SAMPLE)
            second = export_native_project(raw, root / "scummc", root / "second.zip",
                                           fake_runner, story_raw=SAMPLE)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with ZipFile(first) as archive:
                self.assertEqual(sorted(archive.namelist()),
                                 ["README.txt", "game-goal.json", "project.json", "story.json",
                                  "tentacle.000", "tentacle.001"])
                self.assertEqual(parse_document(archive.read("project.json").decode("utf-8")),
                                 parse_document(raw))
                manifest = json.loads(archive.read("game-goal.json"))
                self.assertEqual(manifest["condition"], "enter_room")
                self.assertEqual(manifest["room_id"], parse_document(raw).rooms[-1].name)
                self.assertEqual(archive.read("tentacle.000"), b"index")
                self.assertEqual(archive.read("tentacle.001"), b"data")

    def test_player_package_preserves_binaries_and_optional_voice_without_author_files(self):
        from unittest.mock import patch
        from adventure_studio.studio_export import export_native_project
        from adventure_studio.studio_sequences import compose_story_project

        from adventure_studio.scumm_build_dependencies import DEPENDENCY_REPORT_NAME
        from adventure_studio.scumm_link_bundle import LINK_BUNDLE_NAME

        native = compose_story_project(SAMPLE)
        for voiced in (False, True):
            with self.subTest(voiced=voiced), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                upstream = root / "scummc"
                fake_upstream(upstream)

                def linker(_build, _compiler, game, **_kwargs):
                    game.mkdir()
                    for name in ("tentacle.000", "tentacle.001", "game-goal.json"):
                        (game / name).write_bytes(name.encode())
                    for name in (DEPENDENCY_REPORT_NAME, LINK_BUNDLE_NAME):
                        # Even generated by the compiler, author-only metadata stays out.
                        (game / name).write_bytes(b"author-only")
                    if voiced:
                        (game / "tentacle.sou").write_bytes(b"already validated SOU bytes")

                with patch("adventure_studio.studio_export.compile_story_game", linker):
                    development = export_native_project(native, upstream, root / "development.zip", story_raw=SAMPLE)
                    first = export_native_project(native, upstream, root / "player.zip", story_raw=SAMPLE, player_package=True)
                    second = export_native_project(native, upstream, root / "second.zip", story_raw=SAMPLE, player_package=True)
                with self.assertRaisesRegex(ValueError, "Testspiel"):
                    export_native_project(native, upstream, root / "not-playable.zip",
                                          player_package=True, native_inspection=object())
                self.assertFalse((root / "not-playable.zip").exists())
                self.assertEqual(first.read_bytes(), second.read_bytes())
                with ZipFile(development) as original, ZipFile(first) as player:
                    linked = {"tentacle.000", "tentacle.001"} | ({"tentacle.sou"} if voiced else set())
                    self.assertIn(DEPENDENCY_REPORT_NAME, original.namelist())
                    self.assertIn(LINK_BUNDLE_NAME, original.namelist())
                    self.assertEqual(set(player.namelist()), {"README.txt", *linked})
                    for name in linked:
                        self.assertEqual(player.read(name), original.read(name))
                    self.assertIn(b"temporary DOTT compatibility identity", player.read("README.txt"))

    def test_exports_preserve_destination_created_during_compilation(self):
        from adventure_studio.studio_export import export_native_project
        from adventure_studio.studio_sequences import compose_story_project

        native = compose_story_project(SAMPLE)
        for export, raw in ((export_playable, SAMPLE), (export_native_project, native)):
            with self.subTest(export=export.__name__), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                fake_upstream(root / "scummc")
                output = root / "game.zip"

                def fake_runner(args, **kwargs):
                    target = Path(args[args.index("-o") + 1])
                    if args[0].endswith("/sld"):
                        target.with_suffix(".000").write_bytes(b"index")
                        target.with_suffix(".001").write_bytes(b"data")
                        output.write_bytes(b"concurrent export")
                    else:
                        target.write_bytes(b"compiled")

                with self.assertRaisesRegex(ValueError, "already exists"):
                    export(raw, root / "scummc", output, fake_runner)
                self.assertEqual(output.read_bytes(), b"concurrent export")
                self.assertEqual({path.name for path in root.iterdir()}, {"scummc", "game.zip"})

    def test_failed_zip_publication_leaves_no_partial_file(self):
        from unittest.mock import patch
        from adventure_studio.studio_export import export_native_project
        from adventure_studio.studio_sequences import compose_story_project

        native = compose_story_project(SAMPLE)
        for export, raw in ((export_playable, SAMPLE), (export_native_project, native)):
            with self.subTest(export=export.__name__), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                fake_upstream(root / "scummc")
                output = root / "game.zip"

                def fake_runner(args, **kwargs):
                    target = Path(args[args.index("-o") + 1])
                    if args[0].endswith("/sld"):
                        target.with_suffix(".000").write_bytes(b"index")
                        target.with_suffix(".001").write_bytes(b"data")
                    else:
                        target.write_bytes(b"compiled")

                def fail_publish(source, destination):
                    self.assertEqual(source.parent.parent, output.parent)
                    self.assertEqual(destination, output)
                    self.assertFalse(output.exists())
                    with ZipFile(source) as archive:
                        self.assertIsNone(archive.testzip())
                    raise OSError("publication failed")

                with patch("adventure_studio.studio_export.os.link", side_effect=fail_publish):
                    with self.assertRaisesRegex(OSError, "publication failed"):
                        export(raw, root / "scummc", output, fake_runner)
                self.assertFalse(output.exists())
                self.assertEqual({path.name for path in root.iterdir()}, {"scummc"})

    def test_invalid_input_and_existing_output_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fake_upstream(root / "scummc")
            output = root / "game.zip"
            with self.assertRaises(ValueError):
                export_playable("{}", root / "scummc", output)
            self.assertFalse(output.exists())
            output.write_bytes(b"untouched")
            with self.assertRaisesRegex(ValueError, "already exists"):
                export_playable(SAMPLE, root / "scummc", output)
            self.assertEqual(output.read_bytes(), b"untouched")


if __name__ == "__main__":
    unittest.main()

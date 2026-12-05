"""Generator contract for room-owned names, independent of browser timing."""
import re
import tempfile
import unittest
from pathlib import Path

from adventure_studio.localization import LanguageCatalog, LocalizedLine
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.story_document import build_story_document
from adventure_studio.story_localization import story_text_inventory
from adventure_studio.studio_sequences import append_sequence_step
from test_scumm_toolchain import EXAMPLE, fake_upstream


class NativeRoomObjectRenamePersistenceTest(unittest.TestCase):
    def test_room_entry_recovers_the_last_of_two_names_without_touching_other_rooms(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            build = root / "build"
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), build)
            fake_upstream(root / "compiler")
            project = build / "project.json"
            raw = project.read_text(encoding="utf-8")
            harbor = next(room for room in parse_document(raw).rooms if room.name == "Harbor")
            door, = [hotspot for hotspot in harbor.hotspots if hotspot.exit_destination == "Cellar"]
            for verb, name in (("Close", "Hidden Cellar"), ("Push", "Supply Passage")):
                raw = append_sequence_step(raw, harbor.name, door.id, verb,
                                           "Objekt umbenennen", None, None, door.id, None,
                                           subtitle=name)
            project.write_text(raw, encoding="utf-8")

            def compile_probe(args, **_):
                target = Path(args[args.index("-o") + 1])
                if args[0].endswith("/sld"):
                    target.with_suffix(".000").write_bytes(b"index")
                    target.with_suffix(".001").write_bytes(b"data")
                else:
                    target.write_bytes(b"room")

            compile_story_game(build, root / "compiler", root / "game", runner=compile_probe)
            inputs = build / "resources"
            source = (inputs / "Harbor.scc").read_text(encoding="utf-8")
            header = (inputs / "common.sch").read_text(encoding="utf-8")
            entry = source.partition("local script entry()")[2]
            before_entry = source.partition("local script entry()")[0]
            notation = tuple(re.finditer(
                rf'if\s*\(\s*(\w+)\s*==\s*(\d+)\s*\)\s*\{{?\s*'
                rf'setObjectName\({door.id},"(Hidden Cellar|Supply Passage)"\);', entry))
            self.assertEqual(len(notation), 2, "Both possible object names must be recoverable on re-entry")
            symbols = {match[1] for match in notation}
            values = {int(match[2]) for match in notation}
            self.assertEqual(len(symbols), 1)
            self.assertEqual(len(values), 2)
            self.assertNotIn(0, values)  # Before any rename, keep the default.
            symbol, = symbols
            self.assertIn(f"int {symbol};", header)
            for match in notation:
                self.assertIn(f"{symbol} = {match[2]};", before_entry)
                self.assertIn(f'setObjectName({door.id},"{match[3]}");', before_entry)
            unrelated = (inputs / "Cellar.scc").read_text(encoding="utf-8")
            self.assertNotIn(symbol, unrelated)


    def test_language_refresh_falls_back_to_the_catalog_only_before_any_rename(self):
        with tempfile.TemporaryDirectory() as work:
            build = Path(work)
            build_story_document(EXAMPLE.read_text(encoding="utf-8"), build)
            doc = parse_document((build / "project.json").read_text(encoding="utf-8"))
        harbor = next(room for room in doc.rooms if room.name == "Harbor")
        door, = [hotspot for hotspot in harbor.hotspots if hotspot.exit_destination == "Cellar"]
        lines = tuple(LocalizedLine(key, (("de", "Kellertor" if key.endswith(f".{door.id.lower()}.label") else value),
                                           ("en", value)))
                      for key, value in story_text_inventory(doc).items())
        catalog = LanguageCatalog("en", ("de", "en"), lines)
        source = scummc_room_source(harbor, catalog, runtime_object_names={door.id: ("Hidden Cellar",)})
        _, _, scripts = source.partition("local script watchLanguage()")
        watch, _, entry = scripts.partition("local script entry()")
        expected_order = (
            rf'if\s*\(\w+ == 1\) setObjectName\({door.id},"Hidden Cellar"\);'
            rf'\s*else \{{\s*if \(GameLanguage == 25701\) setObjectName\({door.id},"Kellertor"\);'
        )
        self.assertRegex(watch, expected_order)
        self.assertRegex(entry, expected_order)
        self.assertIn('if (GameLanguage == 25701) setObjectName(Key,"Schluessel");', watch)

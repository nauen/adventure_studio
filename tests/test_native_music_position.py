"""RED contract for distinct music-position actions and non-repeating Escape."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, import_room_music, sequence_step_fields, set_sequence_skippable,
)
from test_station_imuse_position_fixture import original_position_phrase

JUMP = "Musik zu Schlag springen"
RESUME = "Musik bei Schlag fortsetzen"
ROUTE = ("Control", "Tool", "Pull")


class NativeMusicPositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            music = folder / "position.mid"
            music.write_bytes(original_position_phrase())
            cls.raw = import_room_music(cls.original, "Control", "ControlPosition", str(music))

    def append(self, raw, kind, value):
        return append_sequence_step(raw, *ROUTE, kind, None, None, None, value)

    def compiled(self, raw):
        document = parse_document(raw)
        room = next(r for r in document.rooms if r.name == "Control")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms,
                                            music_assets=document.music_assets)

    def test_action_and_reopen_keep_distinct_native_meanings(self):
        for kind, function in ((JUMP, "imPlayerJump"), (RESUME, "imPlayerScan")):
            with self.subTest(kind=kind):
                raw = self.append(self.raw, kind, 11)
                self.assertEqual(raw, canonical_json(parse_document(raw)))
                self.assertEqual(sequence_step_fields(raw, "|".join(ROUTE), 0)[:5],
                                 (kind, None, None, None, 11))
                source = self.compiled(raw)
                self.assertIn(f"{function}(ControlPosition, 0, 11, 0);", source)

    def test_escape_only_completes_the_last_seek_that_has_not_yet_run(self):
        raw = self.append(self.raw, JUMP, 9)
        raw = self.append(raw, "Warten", 4)
        raw = self.append(raw, RESUME, 11)
        raw = self.append(raw, "Warten", 4)
        raw = set_sequence_skippable(raw, "|".join(ROUTE), True)
        source = self.compiled(raw)
        self.assertEqual(source.count("int ASMusicPositionDone;"), 1)
        normal, override = source.split("} override {", 1)
        self.assertIn("ASMusicPositionDone = 0;", normal)
        self.assertIn("imPlayerJump(ControlPosition, 0, 9, 0);", normal)
        self.assertIn("imPlayerScan(ControlPosition, 0, 11, 0);", normal)
        self.assertIn("ASMusicPositionDone = 1;", normal)
        self.assertNotIn("imPlayerJump(", override)
        self.assertIn("if (!ASMusicPositionDone)", override)
        self.assertIn("imPlayerScan(ControlPosition, 0, 11, 0);", override)

    def test_later_music_stop_wins_on_escape(self):
        raw = self.append(self.raw, RESUME, 11)
        raw = self.append(raw, "Warten", 4)
        raw = self.append(raw, "Musik stoppen", 1)
        raw = set_sequence_skippable(raw, "|".join(ROUTE), True)
        source = self.compiled(raw)
        self.assertNotIn("ASMusicPositionDone", source)
        self.assertEqual(source.count("imPlayerScan(ControlPosition, 0, 11, 0);"), 1)
        self.assertEqual(source.count("stopMusic();"), 2)

    def test_position_requires_real_midi_and_a_whole_beat_before_end(self):
        with self.assertRaisesRegex(ValueError, "MIDI-Musik"):
            self.append(self.original, RESUME, 11)
        for invalid in (0, 9.5, 25):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "Schlag"):
                self.append(self.raw, JUMP, invalid)

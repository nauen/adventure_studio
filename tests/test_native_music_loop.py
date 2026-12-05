"""Finite phrases in the ordinary editor and exact iMUSE loop operands."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, import_room_music,
    sequence_step_fields, set_sequence_skippable)
from test_station_imuse_loop_fixture import original_loop_phrase

ARM, RELEASE = "Musikphrase wiederholen", "Musikphrase freigeben"
ROUTE = ("Control", "Tool", "Pull")


class NativeMusicLoopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            music = folder / "phrases.mid"
            midi = original_loop_phrase()
            music.write_bytes(midi)
            cls.loop_raw = import_room_music(cls.raw, "Control", "ControlPhrases", str(music))
            music.write_bytes(midi[:12] + bytes((0, 240)) + midi[14:])
            cls.half_division = import_room_music(cls.raw, "Control", "ControlPhrases", str(music))

    def append(self, raw, kind, amount=None, x=None, y=None):
        return append_sequence_step(raw, *ROUTE, kind, None, None, None, amount, x=x, y=y)

    def compiled(self, raw):
        document = parse_document(raw)
        room = next(r for r in document.rooms if r.name == "Control")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms,
                                            music_assets=document.music_assets)

    def test_roundtrip_and_escape_release_without_restarting_music(self):
        raw = self.append(self.loop_raw, ARM, 2, 7, 15)
        raw = self.append(raw, "Warten", 15)
        raw = self.append(raw, RELEASE)
        ident = "|".join(ROUTE)
        raw = set_sequence_skippable(raw, ident, True)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, ident, 0)[:7], (ARM, None, None, None, 2, 7, 15))
        self.assertEqual(sequence_step_fields(raw, ident, 2)[0], RELEASE)
        section = self.compiled(raw).split("case Pull:", 1)[1].split("case LookAt:", 1)[0]
        self.assertIn("imPlayerSetLoop(ControlPhrases, 2, 7, 0, 15, 0);", section)
        self.assertEqual(section.count("imPlayerClearLoop(ControlPhrases);"), 2)
        self.assertNotIn("startMusic(", section)

    def test_score_beats_are_converted_to_480_tick_imuse_units(self):
        raw = self.append(self.half_division, ARM, 2, 8, 15)
        self.assertIn("imPlayerSetLoop(ControlPhrases, 2, 4, 240, 8, 0);", self.compiled(raw))

    def test_invalid_span_and_unassigned_music_are_rejected(self):
        for raw, repetitions, first, after in (
            (self.raw, 2, 7, 15),
            (self.loop_raw, 2, 7, 8),
            (self.loop_raw, 2, 7, 33),
            (self.loop_raw, 0, 7, 15),
            (self.loop_raw, 2, 7.5, 15),
        ):
            with self.subTest(repetitions=repetitions, first=first, after=after), self.assertRaises(ValueError):
                self.append(raw, ARM, repetitions, first, after)

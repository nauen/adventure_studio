"""Regular station action, saved percent/duration, and the stock v6 cue contract."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ACTION = "Musiklautstärke ändern"
TARGET = ("Airlock", "EvacuationPanel", "Pull")


class NativeMusicLevelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def author(self, *steps):
        raw = self.raw
        for kind, amount, x in steps:
            raw = append_sequence_step(raw, *TARGET, kind, None, None, None, amount, x=x)
        return raw

    def compiled(self, raw):
        document = parse_document(raw)
        room = next(r for r in document.rooms if r.name == "Airlock")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room, inventory_rooms=document.rooms)

    def test_roundtrip_fade_and_escape_settles_without_restarting(self):
        raw = self.author((ACTION, 30, 2.75), ("Warten", 4, None), (ACTION, 100, 1))
        identity = "|".join(TARGET)
        raw = set_sequence_skippable(raw, identity, True)
        self.assertEqual(raw, canonical_json(parse_document(raw)))
        self.assertEqual(sequence_step_fields(raw, identity, 0)[:6], (ACTION, None, None, None, 30, 2.75))
        source = self.compiled(raw)
        section = source.split("case Pull:", 1)[1].split("case Push:", 1)[0]
        self.assertIn("imPlayerFade(EvacuationTheme, 38, 275);", section)
        self.assertIn("imPlayerFade(EvacuationTheme, 127, 100);", section)
        self.assertIn("imPlayerFade(EvacuationTheme, 127, 0);", section)
        self.assertNotIn("startMusic(", section)

    def test_later_stop_wins_and_existing_start_stop_is_not_rewritten(self):
        raw = self.author(("Musik starten", 1, None), (ACTION, 30, 1), ("Musik stoppen", 1, None))
        raw = set_sequence_skippable(raw, "|".join(TARGET), True)
        section = self.compiled(raw).split("case Pull:", 1)[1].split("case Push:", 1)[0]
        self.assertIn("startMusic(EvacuationTheme);", section)
        self.assertIn("imPlayerFade(EvacuationTheme, 38, 100);", section)
        self.assertNotIn("imPlayerFade(EvacuationTheme, 38, 0);", section)
        self.assertEqual(section.count("stopMusic();"), 2)

    def test_bad_values_are_explicit_errors(self):
        for level, seconds in ((0, 1), (101, 1), (30, -.01), (30, .001), (30, 25), (False, 1)):
            with self.subTest(level=level, seconds=seconds), self.assertRaises(ValueError):
                self.author((ACTION, level, seconds))

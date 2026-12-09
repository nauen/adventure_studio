"""Contract: select a second music asset without replacing the room theme."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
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
        self.assertRegex(case, r"imStartSound\(\s*ExtraSignal\s*\)")
        self.assertRegex(case, r"imPlayerSetVolume\(\s*ExtraSignal\s*,\s*51\s*\)")
        self.assertRegex(case, r"imStopSound\(\s*ExtraSignal\s*\)")
        self.assertRegex(case.split("} override {", 1)[1], r"imStopSound\(\s*ExtraSignal\s*\)")
        self.assertNotRegex(case, r"(startMusic|stopMusic|imStopAllSounds)\(")
        self.assertNotIn(self.theme.id, case)

    def test_missing_track_is_rejected_not_silently_converted_to_ambient_music(self):
        with self.assertRaisesRegex(ValueError, "Musikstück|Musikressource"):
            append_sequence_step(self.two, *KEY, "Musik starten", None, None, "NotImported", None)

"""Authoring contract: fine detune differs from transposition."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_music_playback import MusicPlaybackStep, music_playback_command
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, import_room_music, sequence_step_fields
from test_station_imuse_position_fixture import original_position_phrase

KIND = "Tonhöhe eines Musikstücks fein verstimmen"
ROUTE = ("Control", "Tool", "Pull")
TITLE = "FineTune"

class FineDetuneTest(unittest.TestCase):
    def test_detune_emits_the_native_command_without_restarting_or_transposing(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            music = folder / "fine.mid"
            music.write_bytes(original_position_phrase())
            raw = import_room_music(original, "Control", TITLE, str(music), assign=False)
            raw = append_sequence_step(raw, *ROUTE, KIND, None, None, TITLE, 96)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "|".join(ROUTE), 0)[:5], (KIND, None, None, TITLE, 96))
        room = next(r for r in doc.rooms if r.name == "Control")
        exported = inject_interaction_sequences(scummc_room_source(room), room.name,
                    doc.interaction_sequences, doc.actors, doc.costumes, room,
                    inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        self.assertIn("imPlayerSetDetune(ResRoom::ASMusic_FineTune,96);", exported)
        self.assertNotIn("imPlayerSetTranspose(ResRoom::ASMusic_FineTune", exported)
        self.assertNotIn("startMusic(ResRoom::ASMusic_FineTune", exported)


    def test_neutral_resets_only_fine_detune_and_noninteger_values_are_rejected(self):
        step = MusicPlaybackStep(TITLE, "detune", 0)
        self.assertEqual(music_playback_command(step, lambda value: value), "imPlayerSetDetune(FineTune,0);")
        for value in (True, 1.5, 128, -128):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Feinstimmung"):
                MusicPlaybackStep(TITLE, "detune", value)


if __name__ == "__main__":
    unittest.main()

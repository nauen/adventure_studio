"""Authoring contract for actual classic iMUSE jump events."""
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_music_playback import MusicPlaybackStep, music_jump_hook_ids
from adventure_studio.studio_midi_tracks import _write_vlq, read_midi
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, import_room_music, sequence_step_fields, set_sequence_condition,
)

KIND = "Musik an einer Verzweigungsmarke umleiten"
ROUTE = ("Control", "Tool", "Pull")
MUSIC = "PuzzleBranch"


def puzzle_midi():
    data = bytearray()

    def event(delta, message):
        data.extend(_write_vlq(delta))
        data.extend(message)

    def note(midi, delta=0, duration=360):
        event(delta, bytes((0x90, midi, 100)))
        event(duration, bytes((0x80, midi, 0)))

    def hook(ident, beat, delta):
        # Manufacturer 0x7d, command 48, unused channel, then paired nibbles.
        fields = pack(">BHHH", ident, 0, beat, 0)
        nibbles = bytes(n for byte in fields for n in (byte >> 4, byte & 15))
        message = b"\x7d\x30\x00" + nibbles + b"\xf7"
        event(delta, b"\xf0" + _write_vlq(len(message)) + message)

    event(0, b"\xff\x51\x03\x07\xa1\x20")
    event(0, b"\xc0\x50")
    note(57, duration=360)
    for _ in range(3):
        note(57, delta=120, duration=360)
    hook(1, 9, 120)
    hook(2, 13, 0)
    note(64, delta=60, duration=1200)
    note(72, delta=720, duration=1200)
    note(79, delta=720, duration=1200)
    event(120, b"\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(data)) + data


class MusicBranchContract(unittest.TestCase):
    def test_two_embedded_native_jump_events_share_a_music_boundary(self):
        track, = read_midi(puzzle_midi()).tracks
        hooks = [e for e in track.events if e.message.startswith(b"\xf0")]
        self.assertEqual([e.tick for e in hooks], [1920, 1920])
        self.assertEqual([e.message[6] for e in hooks], [1, 2])
        self.assertEqual(music_jump_hook_ids(puzzle_midi()), (1, 2))
        for value in (0, 128, True, 2.5):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Verzweigungsmarke"):
                MusicPlaybackStep(MUSIC, "branch_hook", value)

    def test_named_score_hook_is_authorable_and_never_seeks_immediately(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            music = folder / "branches.mid"
            music.write_bytes(puzzle_midi())
            raw = import_room_music(original, "Control", MUSIC, str(music), assign=False)
            raw = append_sequence_step(raw, *ROUTE, KIND, None, None, MUSIC, 2)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        fields = sequence_step_fields(raw, "|".join(ROUTE), 0)
        self.assertEqual((fields[0], fields[3], fields[4]), (KIND, MUSIC, 2))
        room = next(r for r in doc.rooms if r.name == "Control")
        exported = inject_interaction_sequences(scummc_room_source(room), room.name,
                    doc.interaction_sequences, doc.actors, doc.costumes, room,
                    inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        self.assertIn("imPlayerSetHook(ResRoom::ASMusic_PuzzleBranch, 0, 2, 0);", exported)
        self.assertNotIn("imPlayerJump(PuzzleBranch,", exported)


    def test_the_same_interaction_uses_a_different_hook_when_the_puzzle_state_changes(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            music = folder / "branches.mid"
            music.write_bytes(puzzle_midi())
            raw = import_room_music(original, "Control", MUSIC, str(music), assign=False)
            raw = append_sequence_step(raw, "Control", "Tool", "Push", "Spielvariable setzen",
                                       None, None, "var:PuzzleMusicMode", 2)
            raw = append_sequence_step(raw, *ROUTE, KIND, None, None, MUSIC, 2)
            raw = set_sequence_condition(raw, "|".join(ROUTE), "var:PuzzleMusicMode", 2)
            raw = append_sequence_step(raw, *ROUTE, KIND, None, None, MUSIC, 1)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(r for r in doc.rooms if r.name == "Control")
        exported = inject_interaction_sequences(scummc_room_source(room), room.name,
                    doc.interaction_sequences, doc.actors, doc.costumes, room,
                    inventory_rooms=doc.rooms, music_assets=doc.music_assets)
        begin = exported.index("case Pull:")
        on = exported.index("imPlayerSetHook(ResRoom::ASMusic_PuzzleBranch, 0, 2, 0);", begin)
        otherwise = exported.index("imPlayerSetHook(ResRoom::ASMusic_PuzzleBranch, 0, 1, 0);", on)
        self.assertIn("ASGameVar_PuzzleMusicMode", exported[begin:on])
        self.assertIn("return;", exported[on:otherwise])


if __name__ == "__main__":
    unittest.main()

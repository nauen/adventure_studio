"""Score fixture for a finite iMUSE loop with an independent late marker."""
import struct
import unittest

from adventure_studio.music_demo import _vlq
from adventure_studio.studio_midi_tracks import read_midi


def original_loop_phrase():
    track = bytearray()

    def event(delta, *message):
        track.extend(_vlq(delta))
        track.extend(message)

    event(0, 0xFF, 0x51, 3, 0x07, 0xA1, 0x20)  # 120 bpm
    event(0, 0xC0, 0x13)
    for index in range(32):
        note = 57 if index < 6 else 62 if index < 14 else 66 if index < 22 else 72
        event(0 if index == 0 else 96, 0x90, note, 100)
        event(384, 0x80, note, 0)
    event(96, 0xFF, 0x2F, 0)
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480)
            + b"MTrk" + struct.pack(">I", len(track)) + track)


class StationImuseLoopFixtureTest(unittest.TestCase):
    def test_phrase_makes_loop_entry_exit_and_later_marker_distinguishable(self):
        midi = read_midi(original_loop_phrase())
        self.assertEqual((midi.kind, midi.division, len(midi.tracks)), (0, 480, 1))
        notes = tuple((e.tick // 480 + 1, e.message[1]) for e in midi.tracks[0].events
                      if e.message[0] == 0x90)
        self.assertEqual(tuple(beat for beat, _ in notes), tuple(range(1, 33)))
        self.assertEqual(tuple(note for _, note in notes),
                         (57,) * 6 + (62,) * 8 + (66,) * 8 + (72,) * 10)
        self.assertEqual(midi.tracks[0].events[-1].tick, 32 * 480)

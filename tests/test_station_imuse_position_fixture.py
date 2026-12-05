"""Held-note witness for the difference between jumping and scanning MIDI."""
from struct import pack
import unittest

from adventure_studio.music_demo import _vlq
from adventure_studio.studio_midi_tracks import read_midi


def original_position_phrase():
    payload = bytearray()

    def event(delta, *bytes_):
        payload.extend(_vlq(delta))
        payload.extend(bytes_)

    event(0, 0xFF, 0x51, 3, 0x07, 0xA1, 0x20)
    event(0, 0xC0, 19)
    for index in range(14):
        event(0 if index == 0 else 96, 0x90, 57, 100)
        event(384, 0x80, 57, 0)
    # Program and held note start four beats before the destination.
    event(96, 0xC0, 20)
    event(0, 0x90, 62, 100)
    event(10 * 480, 0x80, 62, 0)
    event(0, 0xC0, 19)
    for index in range(8):
        event(0 if index == 0 else 96, 0x90, 66, 100)
        event(384, 0x80, 66, 0)
    event(96, 0xFF, 0x2F, 0)
    return (b"MThd" + pack(">IHHH", 6, 0, 1, 480)
            + b"MTrk" + pack(">I", len(payload)) + payload)


class StationImusePositionFixtureTests(unittest.TestCase):
    def test_destination_has_no_note_event_to_fake_restoration(self):
        midi = read_midi(original_position_phrase())
        self.assertEqual((midi.kind, midi.division, len(midi.tracks)), (0, 480, 1))
        events = midi.tracks[0].events
        destination = 18 * midi.division
        held = [e for e in events if e.message in (b"\x90\x3e\x64", b"\x80\x3e\x00")]
        self.assertEqual([e.tick for e in held], [14 * 480, 24 * 480])
        self.assertTrue(held[0].tick < destination < held[1].tick)
        self.assertFalse(any(e.tick == destination for e in events))
        self.assertTrue(any(e.tick == 14 * 480 and e.message == b"\xc0\x14" for e in events))
        self.assertTrue(any(e.tick == 24 * 480 and e.message == b"\x90\x42\x64" for e in events))

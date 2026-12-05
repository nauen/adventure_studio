"""Check the score independently of its writer and require its later marker."""
import struct
import unittest

from station_imuse_fixture import original_music_level_phrase


class StationImuseFixtureTest(unittest.TestCase):
    def test_comparison_phrase_has_fixed_envelopes_and_a_later_marker(self):
        blob = original_music_level_phrase()
        self.assertEqual(struct.unpack_from(">4sIHHH4sI", blob),
                         (b"MThd", 6, 0, 1, 480, b"MTrk", len(blob) - 22))
        track = blob[22:]
        self.assertEqual(track[:10], b"\x00\xff\x51\x03\x07\xa1\x20\x00\xc0\x13")
        tick, i, notes = 0, 10, []
        while i < len(track):
            delta = 0
            while True:
                byte = track[i]
                i += 1
                delta = (delta << 7) + (byte & 127)
                if byte < 128:
                    break
            tick += delta
            status, key, value = track[i:i + 3]
            i += 3
            if (status, key, value) == (0xFF, 0x2F, 0):
                break
            notes.append((tick, status, key, value))
        self.assertEqual((tick, i), (23040, len(track)))
        for index in range(48):
            note = 60 if index < 32 else 72
            self.assertEqual(notes[2*index:2*index+2],
                             [(index*480, 0x90, note, 100), (index*480+384, 0x80, note, 0)])

"""Self-test the acceptance oracle without claiming native playback."""
from math import pi, sin
from struct import pack
import unittest

from station_named_music_pcm import FREQUENCIES, LAYER, THEME, midi_track, verify_named_mix


class NamedMusicPcmTest(unittest.TestCase):
    def synth(self, *, shared_stop=False, restart=False, shared_gain=False, layer_gain=.4):
        rate = 8000
        data = bytearray()
        for i in range(5 * rate):
            sec = i / rate
            theme = 1400 if not shared_stop or sec < 3 else 0
            if shared_gain and 2 <= sec < 3:
                theme *= .33
            layer = 1400 if 1 <= sec < 2 else 1400 * layer_gain if 2 <= sec < 3 else 0
            f = FREQUENCIES[sec >= 4 and not restart]
            frame = round(theme * sin(2 * pi * f * sec) + layer * sin(2 * pi * FREQUENCIES[2] * sec))
            data.extend(pack("<hh", frame, frame))
        return bytes(data), rate

    def test_asset_fixtures_are_distinct(self):
        theme, layer = midi_track(THEME, 0), midi_track(LAYER, 2)
        self.assertNotEqual(theme, layer)
        for data in (theme, layer):
            self.assertEqual(data[:14], b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x01\xe0")
            self.assertEqual(int.from_bytes(data[18:22], "big"), len(data[22:]))

    def test_measures_intended_mix_and_rejects_shared_changes(self):
        windows = {key: (i+.2, i+.7) for i, key in enumerate(("before", "layers", "quieter", "stopped", "next_note"))}
        raw, rate = self.synth()
        verify_named_mix(raw, windows, rate)
        nonlinear, rate = self.synth(layer_gain=.16)
        verify_named_mix(nonlinear, windows, rate)
        for wrong_gain in (0, 1):
            with self.subTest(wrong_gain=wrong_gain), self.assertRaises(AssertionError):
                bad, rate = self.synth(layer_gain=wrong_gain)
                verify_named_mix(bad, windows, rate)
        for problem in ("shared_stop", "restart", "shared_gain"):
            with self.subTest(problem=problem), self.assertRaises(AssertionError):
                bad, rate = self.synth(**{problem: True})
                verify_named_mix(bad, windows, rate)

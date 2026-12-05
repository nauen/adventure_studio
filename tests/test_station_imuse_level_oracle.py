"""Positive and adversarial controls for the native music measurement."""
from math import pi, sin
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import wave

from station_imuse_level_oracle import LevelWindows, prove_level_change, read_sdl_capture, read_wav


class LevelOracleTest(unittest.TestCase):
    rate = 2200
    windows = LevelWindows((1, 2), (5, 6), (11, 13), (16.25, 17.75))

    def capture(self, mode, lead):
        samples = []
        for i in range(20 * self.rate):
            t = i / self.rate - lead
            score_t = t - 7 if mode == "restart" and t >= 7 else t
            marker = score_t >= 16
            pitch = 523.251131 if marker else 261.625565
            level = (3000 if t >= 0 else 0) * (1 if score_t % .5 < .4 else .06)
            if 5 <= t < 6 and mode in ("duck", "restart", "unstable"):
                level *= .093
            if 5 <= t < 6 and mode == "wrong_level":
                level *= .33
            if (5 <= t < 6 and mode == "silent") or (12.05 <= t < 13.1 and mode == "unstable"):
                level = 0
            # A radio-like second sound overlaps the duck; it must not be
            # mistaken for still-playing music in the tone-specific check.
            interference = 1000 * sin(2 * pi * 370 * t) if 5 <= t < 6 else 0
            samples.append(round(level * sin(2 * pi * pitch * score_t) + interference))
        return self.rate, (samples, [-sample for sample in samples])

    def measure(self, mode):
        return prove_level_change(self.capture("control", .2), self.capture(mode, .4),
                                  control_start=.2, candidate_start=.4, windows=self.windows, native_level=38)

    def test_wav_reader_preserves_stereo_and_validates_geometry(self):
        with TemporaryDirectory() as output:
            path = Path(output) / "native.wav"
            with wave.open(str(path), "wb") as target:
                target.setparams((2, 2, self.rate, 0, "NONE", "not compressed"))
                target.writeframes(struct.pack("<4h", 13, -13, -8, 8))
            self.assertEqual(read_wav(path), (self.rate, ((13, -8), (-13, 8))))
            with wave.open(str(path), "wb") as target:
                target.setparams((1, 1, self.rate, 0, "NONE", "not compressed"))
                target.writeframes(bytes([128, 128]))
            with self.assertRaisesRegex(ValueError, "16-bit"):
                read_wav(path)

    def test_sdl_input_uses_explicit_rate_and_complete_stereo_frames(self):
        with TemporaryDirectory() as output:
            path = Path(output) / "native.raw"
            path.write_bytes(struct.pack("<4h", 13, -13, -8, 8))
            rate, samples = read_sdl_capture(path, rate=44100)
            self.assertEqual(rate, 44100)
            self.assertEqual(tuple(map(tuple, samples)), ((13, -8), (-13, 8)))
            path.write_bytes(b"abc")
            with self.assertRaisesRegex(ValueError, "complete stereo"):
                read_sdl_capture(path, rate=44100)

    def test_duck_and_restore_with_original_score_marker(self):
        levels = self.measure("duck")
        self.assertAlmostEqual(levels["ducked"], .093, delta=.012)

    def test_unchanged_wrong_level_and_muting_fail(self):
        for mode in ("control", "wrong_level", "silent"):
            with self.subTest(mode=mode), self.assertRaisesRegex(AssertionError, "quieter but stay audible"):
                self.measure(mode)

    def test_restart_and_transient_recovery_fail_for_different_reasons(self):
        with self.assertRaisesRegex(AssertionError, "marker.*restart"):
            self.measure("restart")
        with self.assertRaisesRegex(AssertionError, "did not recover"):
            self.measure("unstable")

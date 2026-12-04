"""Recognize two distinctive new audio payloads rather than generic sound activity."""

from math import pi, sin
from struct import pack
import unittest

from adventure_studio.scumm_device_sound_probe import (
    classify_device_tone, make_device_sound_probe_variants,
)


def signal(frequency, sample_rate=8000):
    return b"".join(pack("<h", round(12000 * sin(2 * pi * frequency * i / sample_rate)))
                    for i in range(sample_rate // 3))


class DeviceSoundProbeTest(unittest.TestCase):
    def test_authored_fixture_writes_distinct_midi_events_for_the_two_devices(self):
        gm, adlib = make_device_sound_probe_variants()
        self.assertEqual((gm.kind, adlib.kind), ("gmd", "adl"))
        self.assertTrue(all(track.data.startswith(b"MThd") for track in (gm, adlib)))
        self.assertNotEqual(gm.data, adlib.data)
        self.assertIn(b"\x90\x4c\x60", gm.data)
        self.assertIn(b"\x90\x45\x60", adlib.data)

    def test_detects_the_selected_track_and_does_not_count_silence_as_proof(self):
        self.assertEqual(classify_device_tone(signal(659.25), 8000), "gmd")
        self.assertEqual(classify_device_tone(signal(217), 8000), "adl")
        self.assertIsNone(classify_device_tone(signal(731), 8000))
        self.assertIsNone(classify_device_tone(signal(440), 8000))
        self.assertIsNone(classify_device_tone(b"\0" * 8000, 8000))
        self.assertIsNone(classify_device_tone(signal(440)[:5], 8000))

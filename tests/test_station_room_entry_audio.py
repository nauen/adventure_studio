"""Protect the arrival marker from aliasing the two original cues."""
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_voc_fixture import original_voc_effect
from replay_station_room_entry import RATE, MIN_ARRIVAL_POWER, voice_power


class StationRoomEntryAudioTest(unittest.TestCase):
    def test_native_time_constant_preserves_arrival_tone_distinction(self):
        with TemporaryDirectory() as work:
            pcm_file = Path(work) / "audio.raw"
            self.assertEqual(voice_power(pcm_file), 0)
            for frequency in (660, 880, 1130):
                voc = original_voc_effect(frequency, 1000)
                source = voc[32:-1]
                native_rate = 1_000_000 / (256 - voc[30])
                for phase in (0, 60, 207):
                    with self.subTest(frequency=frequency, phase=phase):
                        pcm = array("h")
                        for n in range(phase, phase + RATE // 5):
                            sample = (source[int(n * native_rate / RATE)] - 128) * 128
                            pcm.extend((sample, sample))
                        pcm_file.write_bytes(pcm.tobytes())
                        self.assertEqual(voice_power(pcm_file) >= MIN_ARRIVAL_POWER,
                                         frequency == 1130)

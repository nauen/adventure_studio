"""Quiet authored phrases are not the same as a missing native audio track."""
from pathlib import Path
import unittest
import numpy as np
from professor_audio_witness import assert_source, assert_continuous, RATE, FRAME


class ProfessorAudioWitnessTest(unittest.TestCase):
    def test_quiet_archive_source_matches_but_real_dropout_is_rejected(self):
        assets=Path(__file__).resolve().parents[1]/"examples/professor_chapter/audio"
        vocs={p.stem:p.read_bytes() for p in assets.glob("*.voc")}
        key="Archive-Originalmusik"
        voc=vocs[key]
        source=np.frombuffer(voc[32:-1],"u1").astype(float)-128
        # Simulate the native volume scaling on the exact authored source.
        # This is a unit test of the witness, never native audio evidence.
        capture=np.interp(np.arange(RATE*8)*11025/RATE,np.arange(len(source)),source)
        capture=np.repeat(np.round(100*capture).astype("<i2"),2)
        assert_source(capture.tobytes(),(key,voc),tuple((k,v) for k,v in vocs.items() if k!=key))
        capture[RATE*4:RATE*5]=0 # Half-second real dropout in the stereo recording.
        with self.assertRaisesRegex(AssertionError,"became silent"):
            assert_continuous(capture.tobytes(),voc)

    def test_native_22050_storm_uses_real_pcm_phase_not_the_encoded_rate(self):
        assets=Path(__file__).resolve().parents[1]/"examples/ai_new_adventure/expansion/audio"
        voc=(assets/"weather-deck-ambience.voc").read_bytes()
        assert voc[30]==0xd3
        source=np.frombuffer(voc[32:-1],"u1").astype(float)-128
        # The stock interpreter maps the encoded 0xd3 divisor to 22050;
        # choose an odd source phase to represent a recording starting mid-loop.
        capture=np.interp(54321+np.arange(RATE*6)*22050/RATE,np.arange(len(source)),source)
        capture=np.repeat(np.round(100*capture).astype("<i2"),2)
        scores=assert_source(capture.tobytes(),("WeatherDeckStorm",voc),())
        self.assertGreater(scores["WeatherDeckStorm"],.95)

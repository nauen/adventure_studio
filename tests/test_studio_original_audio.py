"""One real stereo PCM WAV to native PCM preview and explicit adoption."""
from io import BytesIO
import math
import struct
import unittest
import wave

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_original_audio import review_original_audio, adopt_original_audio, RATE


def original_wav(amplitude):
    samples = BytesIO()
    with wave.open(samples, "wb") as file:
        file.setnchannels(2); file.setsampwidth(2); file.setframerate(44100)
        file.writeframes(b"".join(struct.pack("<hh", round(amplitude*math.sin(2*math.pi*310*i/44100)),
                                              round(amplitude*math.sin(2*math.pi*440*i/44100)))
                                 for i in range(44100)))
    return samples.getvalue()


class OriginalAudioTest(unittest.TestCase):
    def test_exact_native_preview_replace_and_stale_review(self):
        raw=canonical_json(GameDocument("Audio", (scrolling_fixture(),destination_fixture())))
        wav=original_wav(12000)
        draft=review_original_audio(raw,"Harbor","HarborScore",wav,False)
        self.assertIn("Noch nicht übernommen",draft.description)
        self.assertFalse(parse_document(raw).sound_assets)
        self.assertEqual(draft.voc[32:-1],wave.open(BytesIO(draft.audio),"rb").readframes(RATE))
        self.assertEqual(len(draft.voc[32:-1]),RATE)
        new=adopt_original_audio(raw,"Harbor","HarborScore",wav,False,draft)
        self.assertEqual(parse_document(new).sound_assets[0].voc,draft.voc)
        second=original_wav(8000)
        with self.assertRaisesRegex(ValueError,"bereits"):
            review_original_audio(new,"Harbor","HarborScore",second,False)
        chosen=review_original_audio(new,"Harbor","HarborScore",second,True)
        with self.assertRaisesRegex(ValueError,"nochmals prüfen"):
            adopt_original_audio(new,"Harbor","HarborScore",wav,True,chosen)
        final=parse_document(adopt_original_audio(new,"Harbor","HarborScore",second,True,chosen))
        self.assertEqual(len(final.sound_assets),1)
        self.assertEqual(final.sound_assets[0].voc,chosen.voc)
        self.assertNotEqual(final.sound_assets[0].voc,draft.voc)
        self.assertEqual(final.rooms,parse_document(raw).rooms)


if __name__=="__main__":
    unittest.main()

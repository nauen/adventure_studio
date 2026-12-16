"""Protect the native witness from treating either original tone as a new cue."""
from array import array
from unittest import TestCase

from adventure_studio.scumm_voc_fixture import original_voc_effect
from st06_alternate_audio import NEW_PITCH, OLD_PITCH, RATE, observe_edited_sound


def pcm_from_authored_voc(frequency):
    voc = original_voc_effect(frequency, 3000)
    source = voc[32:-1]
    native_rate = 1_000_000 / (256 - voc[30])
    pcm = array("h")
    for n in range(RATE * 2):
        sample = (source[int(n * native_rate / RATE)] - 128) * 128
        pcm.extend((sample, sample))
    return pcm.tobytes()


class St06AlternateAudioTest(TestCase):
    def test_selected_cue_and_originals_are_distinct(self):
        frames = [{"seconds": t, "pcm_offset": round(t * RATE) * 4}
                  for t in (0, 1.65, 2.1, 3.8, 4.0)]
        actual = observe_edited_sound(bytes(RATE * 2 * 4) + pcm_from_authored_voc(NEW_PITCH), frames, 4.0)
        self.assertEqual(actual["selected_nominal_hz"], NEW_PITCH)
        self.assertGreaterEqual(actual["matching_100ms_windows"], 3)
        for excluded in (660, OLD_PITCH):
            with self.subTest(excluded=excluded), self.assertRaisesRegex(AssertionError, "alternate tone"):
                observe_edited_sound(bytes(RATE * 2 * 4) + pcm_from_authored_voc(excluded), frames, 4.0)

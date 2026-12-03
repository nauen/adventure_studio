"""Native raw2voc byte layout, PCM retention, and representable sample rates."""
import unittest


class RawPcmVocTests(unittest.TestCase):
    def encoder(self):
        try:
            from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
        except ImportError:
            self.fail("Studio cannot convert unsigned mono raw PCM to native VOC")
        return encode_raw_pcm

    def test_exact_native_type_one_block_at_scummc_default_rate(self):
        payload = bytes((0, 40, 128, 200, 255))
        result = self.encoder()(payload)
        expected = (b"Creative Voice File\x1a\x1a\x00\x0a\x01\x29\x11"
                    b"\x01\x07\x00\x00\xd3\x00" + payload + b"\x00")
        self.assertEqual(result.data, expected)
        self.assertEqual(result.requested_hz, 22050)
        self.assertAlmostEqual(result.native_hz, 1000000 / 45)

    def test_alternate_exact_native_rate_does_not_resample_pcm(self):
        payload = bytes((0, 128, 255)) * 100
        result = self.encoder()(payload, 8000)
        self.assertEqual(result.data[30], 131)
        self.assertEqual(result.data[32:-1], payload)
        self.assertEqual(result.native_hz, 8000)

    def test_invalid_rate_or_missing_input_cannot_wrap_or_generate_empty_sound(self):
        encode = self.encoder()
        for rate in (0, 1000, -8000, True, 8000.5, 65536):
            with self.subTest(rate=rate), self.assertRaises((TypeError, ValueError)):
                encode(b"x", rate)
        for payload in (b"", bytearray(b"1"), "127"):
            with self.subTest(payload=payload), self.assertRaises((TypeError, ValueError)):
                encode(payload)

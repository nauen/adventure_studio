import struct
import unittest

from adventure_studio.localization import CharsetPlan
from adventure_studio.studio_native_charset_assignment import (
    decode_charset_assignment, encode_charset_assignment, NativeCharsetAssignment,
    verify_custom_charset_for_export,
)


def valid_charset(*, extra=True, loss=None):
    supported = set(range(32, 127)) | ({128} if extra else set())
    supported.discard(loss)
    count = 129
    top = 4 + 4 * count
    bits = bytearray()
    offsets = []
    for code in range(count):
        offsets.append(top + len(bits) if code in supported else 0)
        if code in supported:
            bits.extend((2, 1, 0, 0, 0 if code == 32 else 0x80))
    body = bytes(range(1, 16)) + struct.pack("<BBH", 1, 8, count)
    body += struct.pack("<" + "I" * count, *offsets) + bits
    payload = struct.pack("<IH", len(body) - 9, 0x0363) + body
    return b"CHAR" + struct.pack(">I", 8 + len(payload)) + payload


class CustomCharsetAssignmentTest(unittest.TestCase):
    def test_roundtrip_is_lossless_and_matches_required_catalog(self):
        value = NativeCharsetAssignment(valid_charset(), (("ä", 128),))
        stored = encode_charset_assignment(value)
        self.assertEqual(decode_charset_assignment(stored), value)
        self.assertEqual(verify_custom_charset_for_export(value, CharsetPlan((("ä", 128),))), value.char_bytes)

    def test_rejects_bad_ascii_and_reassigned_or_missing_extended_slots(self):
        for value, error in (
            (NativeCharsetAssignment(valid_charset(loss=65), (("ä", 128),)), "0x41"),
            (NativeCharsetAssignment(valid_charset(extra=False), (("ä", 128),)), "0x80"),
            (NativeCharsetAssignment(valid_charset(), (("ä", 129),)), "U\\+00E4"),
            (NativeCharsetAssignment(valid_charset(), ()), "U\\+00E4"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                verify_custom_charset_for_export(value, CharsetPlan((("ä", 128),)))

    def test_rejects_tampered_or_ambiguous_persisted_selection(self):
        value = NativeCharsetAssignment(valid_charset(), (("ä", 128),))
        as_json = encode_charset_assignment(value)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            decode_charset_assignment(dict(as_json, sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "Zuordnung"):
            encode_charset_assignment(NativeCharsetAssignment(value.char_bytes, (("ä", 128), ("ö", 128))))

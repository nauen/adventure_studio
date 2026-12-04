"""One native SOUN id can carry distinct device-selected variant bytes."""
import struct
import unittest

from adventure_studio.scumm_native_soun import NativeSoundVariant, pack_native_soun, unpack_native_soun


def chunk(tag, payload):
    return struct.pack(">4sI", tag, len(payload) + 8) + payload


SMF = bytes.fromhex("4d546864000000060000000100604d54726b0000000400ff2f00")
VOC_HEAD = b"Creative Voice File\x1a\x1a\x00\x0a\x01\x29\x11"
VOC_DATA = bytes.fromhex("0105000083004296ab00")


class ScummNativeSoundTests(unittest.TestCase):
    def test_standalone_midi_uses_a_different_container(self):
        plan = (NativeSoundVariant("midi", SMF),)
        self.assertEqual(pack_native_soun(plan), chunk(b"SOUN", chunk(b"MIDI", SMF)))
        with self.assertRaisesRegex(ValueError, "exklusiv"):
            pack_native_soun((*plan, NativeSoundVariant("gmd", SMF)))

    def test_order_and_payloads_match_the_versioned_scummc_writer(self):
        ordered = (
            NativeSoundVariant("adl", b"AdLib proof data"),
            NativeSoundVariant("rol", b"Roland proof data"),
            NativeSoundVariant("gmd", SMF),
            NativeSoundVariant("voc", VOC_HEAD + VOC_DATA),
            NativeSoundVariant("spk", b"Speaker proof data"),
        )
        expected = chunk(b"SOUN", chunk(b"SOU ",
            chunk(b"ADL ", ordered[0].data) + chunk(b"ROL ", ordered[1].data)
            + chunk(b"GMD ", SMF)
            + chunk(b"SBL ", b"AUhd\0\0\0\x03\0\0\x80" + chunk(b"AUdt", VOC_DATA))
            + chunk(b"SPK ", ordered[4].data)))
        self.assertEqual(pack_native_soun(ordered), expected)
        self.assertEqual(pack_native_soun(tuple(reversed(ordered))), expected)

    def test_speaker_never_reads_or_inherits_the_voc_file(self):
        speaker = NativeSoundVariant("spk", b"separate speaker source")
        self.assertEqual(pack_native_soun((speaker,)), chunk(b"SOUN", chunk(b"SOU ", chunk(b"SPK ", speaker.data))))
        mixed = pack_native_soun((NativeSoundVariant("voc", VOC_HEAD + VOC_DATA), speaker))
        self.assertTrue(mixed.endswith(chunk(b"SPK ", speaker.data)))

    def test_invalid_assignments_show_which_format_or_variant_needs_attention(self):
        v = NativeSoundVariant
        for items, message in (((), "Tonvariante"), ((v("fake", b"a"),), "Unbekannt"),
                               ((v("adl", b"x"), v("adl", b"y")), "doppelt"),
                               ((v("rol", b""),), "leer"),
                               ((v("gmd", b"not a midi"),), "MIDI"),
                               ((v("voc", b"C" * 27),), "VOC"),
                               ((v("voc", VOC_HEAD),), "VOC"),
                               ((v("spk", chunk(b"SOUN", b"x")),), "verschachtelt")):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                pack_native_soun(items)

    def test_decode_roundtrip_preserves_every_original_variant_byte(self):
        variants = (NativeSoundVariant("gmd", SMF), NativeSoundVariant("voc", VOC_HEAD + VOC_DATA),
                    NativeSoundVariant("spk", b"distinct speaker source"))
        self.assertEqual(unpack_native_soun(pack_native_soun(variants)), variants)
        standalone = (NativeSoundVariant("midi", SMF),)
        self.assertEqual(unpack_native_soun(pack_native_soun(standalone)), standalone)

    def test_decode_refuses_invalid_truncated_or_noncanonical_resources(self):
        GMD = chunk(b"GMD ", SMF)
        SPK = chunk(b"SPK ", b"valid input")
        for raw, message in (
            (chunk(b"SOUN", chunk(b"SOU ", SPK + GMD)), "Reihenfolge"),
            (chunk(b"SOUN", chunk(b"SOU ", GMD + GMD)), "doppelt"),
            (chunk(b"SOUN", chunk(b"NONE", b"not a device container")), "SOUN"),
            (chunk(b"SOUN",chunk(b"SOU ", chunk(b"OTHR", b"x"))), "Teilblock"),
            (chunk(b"SOUN", chunk(b"SOU ", GMD))[:-1], "Länge"),
            (chunk(b"SOUN", chunk(b"SOU ", chunk(b"SBL ", b"AUhd\0"))), "VOC"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                unpack_native_soun(raw)


class StockInterpreterSizeContract(unittest.TestCase):
    def test_device_reader_reaches_each_alternative_and_stops_before_next_resource(self):
        from struct import unpack_from
        from adventure_studio.scumm_native_soun import scummvm_sound_resource

        authored = pack_native_soun((NativeSoundVariant("adl", b"AdLib music"),
                                     NativeSoundVariant("gmd", SMF)))
        linked = scummvm_sound_resource(authored)
        self.assertEqual(len(linked), len(authored))
        self.assertNotEqual(linked, authored)
        outer, = unpack_from(">I", linked, 4)
        section, = unpack_from(">I", linked, 12)
        self.assertEqual(len(linked), outer)
        self.assertEqual(len(linked) - 16, section)
        index, chunks = 16, []
        while index < 16 + section:
            tag, length = unpack_from(">4sI", linked, index)
            index += 8
            chunks.append((tag, linked[index:index+length]))
            index += length
        self.assertEqual(index, len(linked))
        self.assertEqual(chunks, [(b"ADL ", b"AdLib music"), (b"GMD ", SMF)])

    def test_direct_midi_uses_length_without_its_header_only_at_link_time(self):
        from struct import unpack_from
        from adventure_studio.scumm_native_soun import scummvm_sound_resource

        original = pack_native_soun((NativeSoundVariant("midi", SMF),))
        linked = scummvm_sound_resource(original)
        self.assertEqual(unpack_from(">I", linked, 12)[0], len(SMF))
        self.assertEqual(linked[16:], SMF)
        self.assertEqual(unpack_from(">I", original, 12)[0], len(SMF) + 8)

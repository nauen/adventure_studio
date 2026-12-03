"""Lossless device assets remain separate from normal Studio voice recordings."""

import unittest

from adventure_studio.scumm_native_soun import NativeSoundVariant, unpack_native_soun
from adventure_studio.studio_native_device_sound import (
    create_device_sound, decode_device_sound, encode_device_sound, native_device_sound_files,
    preview_device_sound, validate_device_sound_targets,
)
from test_scumm_native_soun import SMF, VOC_DATA, VOC_HEAD


class DeviceSoundAssignmentTests(unittest.TestCase):
    def make_selection(self):
        return create_device_sound("Airlock", "WarningTone",
                                   (NativeSoundVariant("gmd", SMF), NativeSoundVariant("voc", VOC_HEAD + VOC_DATA)))

    def test_lossless_roundtrip_and_preview_link_to_single_sound_id(self):
        selection = self.make_selection()
        restored = decode_device_sound(encode_device_sound(selection))
        self.assertEqual(restored, selection)
        self.assertEqual(unpack_native_soun(restored.soun)[1].data, VOC_HEAD + VOC_DATA)
        preview = preview_device_sound(restored)
        self.assertEqual([x.kind for x in preview], ["gmd", "voc"])
        self.assertEqual([x.payload_bytes for x in preview], [len(SMF), len(VOC_HEAD + VOC_DATA)])
        self.assertEqual(native_device_sound_files((selection,)), {"WarningTone.soun": selection.soun})

    def test_invalid_assignment_does_not_overwrite_assets_or_rooms(self):
        selected = self.make_selection()
        validate_device_sound_targets((selected,), rooms={"Airlock", "Lab"}, reserved_ids={"ExistingSound"})
        for items, rooms, reserved, label in (
            ((selected,), {"Lab"}, set(), "Zielraum"),
            ((selected,), {"Airlock"}, {"WarningTone"}, "belegt"),
            ((selected,), {"Airlock"}, {"warningtone"}, "belegt"),
            ((selected, selected), {"Airlock"}, set(), "belegt"),
        ):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, label):
                validate_device_sound_targets(items, rooms=rooms, reserved_ids=reserved)
        with self.assertRaisesRegex(ValueError, "Sound-ID"):
            create_device_sound("Airlock", "../WarningTone", (NativeSoundVariant("midi", SMF),))

    def test_corrupted_assignment_is_detected_before_reaching_the_native_exporter(self):
        value = encode_device_sound(self.make_selection())
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            decode_device_sound(dict(value, sha256="0" * 64))
        with self.assertRaisesRegex(ValueError, "SOUN"):
            decode_device_sound(dict(value, soun_b64="??"))

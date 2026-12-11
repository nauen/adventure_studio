"""A reviewed multi-device upload cannot be applied to different inputs."""

import unittest

from adventure_studio.studio_native_device_sound_preview import (
    accept_device_sound_upload, preview_device_sound_upload,
)
from test_scumm_native_soun import SMF, VOC_DATA, VOC_HEAD


class DeviceSoundPreviewTests(unittest.TestCase):
    def setUp(self):
        self.raw = '{"project":"Station7"}'
        self.room = "Airlock"
        self.sound = "AlarmCue"
        self.uploads = {"gmd": SMF, "voc": VOC_HEAD + VOC_DATA, "adl": None}
        self.scope = {"rooms": {"Airlock", "Bridge"}, "reserved_ids": {"OriginalAlarm"}}

    def preview(self):
        return preview_device_sound_upload(self.raw, self.room, self.sound, self.uploads, **self.scope)

    def test_preview_returns_the_same_reversible_asset_without_modifying_input(self):
        ticket = self.preview()
        selected = accept_device_sound_upload(self.raw, self.room, self.sound, self.uploads, ticket, **self.scope)
        self.assertEqual(selected, ticket.asset)
        self.assertEqual([x.kind for x in ticket.rows], ["gmd", "voc"])
        self.assertTrue(ticket.project_sha256)

    def test_rejects_replaced_audio_room_or_document_even_with_same_id(self):
        ticket = self.preview()
        for raw, room, uploads in (
            (self.raw + "\n", self.room, self.uploads),
            (self.raw, "Bridge", self.uploads),
            (self.raw, self.room, dict(self.uploads, voc=VOC_HEAD + VOC_DATA + b"\x00")),
        ):
            with self.subTest(room=room), self.assertRaisesRegex(ValueError, "nochmals prüfen"):
                accept_device_sound_upload(raw, room, self.sound, uploads, ticket, **self.scope)

    def test_room_name_collision_requires_revalidation(self):
        with self.assertRaisesRegex(ValueError, "belegt"):
            preview_device_sound_upload(self.raw, self.room, "OriginalAlarm", self.uploads, **self.scope)

    def test_whole_soun_keeps_every_device_and_requires_the_same_file(self):
        from adventure_studio.scumm_native_soun import (
            NativeSoundVariant, pack_native_soun, scummvm_sound_resource,
        )

        packed = pack_native_soun((NativeSoundVariant("gmd", SMF),
                                   NativeSoundVariant("voc", VOC_HEAD + VOC_DATA)))
        linked = scummvm_sound_resource(packed)
        ticket = preview_device_sound_upload(self.raw, self.room, self.sound, {}, **self.scope,
                                             sound_block=linked)
        self.assertEqual(ticket.asset, self.preview().asset)
        self.assertEqual(accept_device_sound_upload(self.raw, self.room, self.sound, {}, ticket,
                                                    **self.scope, sound_block=linked), ticket.asset)
        with self.assertRaisesRegex(ValueError, "nochmals prüfen"):
            accept_device_sound_upload(self.raw, self.room, self.sound, {}, ticket,
                                       **self.scope, sound_block=packed)
        with self.assertRaisesRegex(ValueError, "entweder"):
            preview_device_sound_upload(self.raw, self.room, self.sound, self.uploads, **self.scope,
                                        sound_block=linked)
        with self.assertRaises(ValueError):
            preview_device_sound_upload(self.raw, self.room, self.sound, {}, **self.scope,
                                        sound_block=linked[:-1])

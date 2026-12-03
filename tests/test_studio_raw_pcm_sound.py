"""Keep PCM conversion inside Studio's existing persisted room sound path."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.studio_raw_pcm_sound import apply_raw_room_sound, preview_raw_room_sound


class RawRoomSoundTests(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("RawWalk", (scrolling_fixture(), destination_fixture())))
        self.audio = bytes((0, 40, 128, 200, 255)) * 300

    def test_persist_the_exact_generated_voc_and_leave_the_other_room_data(self):
        p = preview_raw_room_sound(self.raw, "Harbor", "HarborVoice", self.audio, 22050)
        self.assertAlmostEqual(p.native_hz, 1000000 / 45)
        raw = apply_raw_room_sound(self.raw, "Harbor", "HarborVoice", self.audio, 22050, p)
        doc = parse_document(raw)
        sound, = doc.sound_assets
        self.assertEqual((sound.id, sound.room), ("HarborVoice", "Harbor"))
        self.assertEqual(sound.voc, encode_raw_pcm(self.audio).data)
        self.assertEqual(doc.rooms, parse_document(self.raw).rooms)
        with self.assertRaisesRegex(ValueError, "bereits"):
            preview_raw_room_sound(raw, "Harbor", "HarborVoice", self.audio, 22050)

    def test_preview_cannot_commit_other_bytes_rate_room_or_identifier(self):
        checked = preview_raw_room_sound(self.raw, "Harbor", "HarborVoice", self.audio, 22050)
        for args in (("Harbor", "HarborVoice", self.audio, 8000),
                     ("Harbor", "OtherVoice", self.audio, 22050),
                     ("Cellar", "HarborVoice", self.audio, 22050),
                     ("Harbor", "HarborVoice", self.audio + b"x", 22050)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "nochmals prüfen"):
                apply_raw_room_sound(self.raw, *args, checked)

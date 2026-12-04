from dataclasses import replace
import json
import unittest

from adventure_studio.scumm_project import (
    InteractionSequence, SoundAsset, VoiceLineStep, VoiceVariant, canonical_json, parse_document,
)
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.studio_classic_voice_marks import edit_voice_native_marks
from test_palette_demo import PaletteDemoTests


class MarkedVoiceProjectTest(unittest.TestCase):
    def setUp(self):
        document = PaletteDemoTests.game()
        self.room = document.rooms[0].name
        self.key = f"{self.room}|Door|Pull"
        audio = encode_raw_pcm(bytes([120,136])*4000).data
        self.voice = VoiceLineStep("Greeting", "The room is ready.", variants=(
            VoiceVariant("de","GreetingGerman","Der Raum ist bereit."),
        ))
        self.baseline = replace(document,
            sound_assets=(SoundAsset("Greeting",self.room,audio),SoundAsset("GreetingGerman",self.room,audio)),
            interaction_sequences=(InteractionSequence(self.room,"Door","Pull",(self.voice,),skippable=True),))
        self.raw = canonical_json(self.baseline)

    def test_native_markers_round_trip_separately_per_existing_language(self):
        self.assertNotIn("native_mouth_ticks", self.raw)
        latest = edit_voice_native_marks(self.raw,self.key,0,True,"42, 94, 143")
        latest = edit_voice_native_marks(latest,self.key,0,True,"",language="de")
        reopened = parse_document(latest)
        result = reopened.interaction_sequences[0].steps[0]
        self.assertEqual(result.native_mouth_ticks,(42,94,143))
        self.assertEqual(result.variants[0].native_mouth_ticks,())
        stored = json.loads(latest)["interaction_sequences"][0]["steps"][0]
        self.assertEqual(stored["native_mouth_ticks"],[42,94,143])
        self.assertEqual(stored["variants"][0]["native_mouth_ticks"],[])
        disabled = edit_voice_native_marks(latest,self.key,0,False,"invalid")
        self.assertIsNone(parse_document(disabled).interaction_sequences[0].steps[0].native_mouth_ticks)
        self.assertEqual(parse_document(disabled).interaction_sequences[0].steps[0].variants[0].native_mouth_ticks,())

    def test_no_native_line_without_recorded_voice_and_no_invented_language(self):
        with self.assertRaisesRegex(ValueError,"Sprachvariante"):
            edit_voice_native_marks(self.raw,self.key,0,True,"42",language="jp")
        no_audio = replace(self.baseline, interaction_sequences=(InteractionSequence(
            self.room,"Door","Pull",(VoiceLineStep(None,"Just the subtitle."),)),))
        with self.assertRaisesRegex(ValueError,"VOC"):
            edit_voice_native_marks(canonical_json(no_audio),self.key,0,True,"42")

    def test_selected_step_view_keeps_base_and_translated_marks_separate(self):
        from adventure_studio.studio_classic_voice_controls import voice_mark_view
        latest=edit_voice_native_marks(self.raw,self.key,0,True,"42,94,143")
        choices, selected, active, marks, info, available=voice_mark_view(latest,self.key,0,None)
        self.assertIn(("DE","de"),choices)
        self.assertIsNone(selected)
        self.assertTrue(active and available)
        self.assertEqual(marks,"42, 94, 143")
        choices, selected, active, marks, info, available=voice_mark_view(latest,self.key,0,"de")
        self.assertEqual(selected,"de")
        self.assertFalse(active)
        self.assertTrue(available)
        self.assertEqual(marks,"")
        self.assertIn("GreetingGerman",info)
        self.assertFalse(voice_mark_view(latest,None,0,None)[-1])

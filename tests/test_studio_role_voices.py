"""A role can be prepared, reviewed, and assigned in one ordinary authoring action."""
import gzip
import json
from pathlib import Path
import unittest

from examples.build_lighthouse_chapter import chapter_story
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, append_sequence_step, set_default_voice_language
from adventure_studio.studio_role_voices import (apply_role_voice, prepare_role_voice, role_plan,
                                               voice_targets, write_voice_preview)
from adventure_studio.scumm_project import parse_document
import wave


class RoleVoiceTest(unittest.TestCase):
    def test_prepare_real_fenna_dialogue_and_authored_scene_steps(self):
        story = chapter_story()
        native = set_default_voice_language(compose_story_project(story), "de")
        native = append_sequence_step(native,"Harbor","ChannelChart","LookAt","Gesprochene Zeile",
                                      "SpeakerHarborMaster",None,None,None,subtitle="Da. Er ist an Deck.")
        native = append_sequence_step(native,"Harbor","ChannelChart","LookAt","Gesprochene Zeile",
                                      None,None,None,None,subtitle="Du wolltest mit dem Tee warten.")
        role = "SpeakerHarborMaster"
        records = json.loads(gzip.decompress(
            (Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter/stimmen.json.gz").read_bytes()))
        calls = []
        def synthesize(text):
            calls.append(text)
            return bytes.fromhex(records["Fenna"][text])
        rows = role_plan(native, role)
        checked = prepare_role_voice(native, role, False, rows, synthesize)
        self.assertEqual(len(checked.recordings), len(rows))
        self.assertLess(len(calls), len(rows))  # repeated replies reuse recordings
        with wave.open(write_voice_preview(checked), "rb") as file:
            self.assertEqual(file.getframerate(),11025)
            self.assertGreater(file.getnframes(),11025)
        altered_rows = [list(row) for row in rows]
        altered_rows[0][3] += "."
        with self.assertRaises(ValueError):
            apply_role_voice(native,role,False,altered_rows,checked)
        changed = apply_role_voice(native,role,False,rows,checked)
        _,restored = parse_studio_project(canonical_studio_project(story,changed))
        self.assertEqual(restored, changed)
        self.assertTrue(all(t.sound_id for t in voice_targets(restored) if t.role==role))
        self.assertTrue(all(not t.sound_id for t in voice_targets(restored) if t.role=="Ego"))
        self.assertEqual(role_plan(restored,role),[])
        before,after = map(parse_document,(native,restored))
        self.assertEqual(before.rooms,after.rooms)
        self.assertEqual(before.costumes,after.costumes)
        self.assertEqual(before.music_assets,after.music_assets)
        self.assertTrue(role_plan(restored,role,True))
        with self.assertRaises(ValueError):
            apply_role_voice(restored,role,False,rows,checked)

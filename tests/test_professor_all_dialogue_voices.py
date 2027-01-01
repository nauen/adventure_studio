"""One basic role workflow includes linear NPC speech and selected player replies."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from math import sin,pi

from examples.build_professor import EXAMPLE,author_project
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.studio_role_voices import voice_targets,role_plan,prepare_role_voice,apply_role_voice
from adventure_studio.studio_sequences import dialogue_voice_lines,edit_dialogue_voice
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_assets import scummc_room_source


class ProfessorAllDialogueVoiceTest(unittest.TestCase):
    def test_linear_npc_and_player_answer_join_existing_role_plan(self):
        with TemporaryDirectory() as tmp:
            story,native=parse_studio_project(author_project(EXAMPLE.read_text(),Path(tmp)))
            targets=voice_targets(native)
            archive=next(t for t in targets if t.id=="room.archive.object.archivist.talk.0")
            answer=next(t for t in targets if t.id=="room.office.dialogue.0.choice.1.caption")
            self.assertEqual(archive.role,"SpeakerArchivist")
            self.assertEqual(answer.role,"Ego")
            self.assertTrue(all(t.sound_id is None for t in targets))
            def synthetic(_text):
                return bytes(round(128+53*sin(2*pi*230*i/11025)) for i in range(2205))
            for role in dict.fromkeys(t.role for t in targets):
                rows=role_plan(native,role)
                checked=prepare_role_voice(native,role,False,rows,synthetic)
                native=apply_role_voice(native,role,False,rows,checked)
            s,restored=parse_studio_project(canonical_studio_project(story,native))
            self.assertEqual(s,story)
            self.assertEqual(restored,native)
            final=parse_document(restored)
            self.assertTrue(all(t.sound_id for t in voice_targets(restored)))
            choices=dict((identity,label) for label,identity in dialogue_voice_lines(restored))
            self.assertIn(archive.id,choices);self.assertIn(answer.id,choices)
            for target in (archive,answer):
                cue=next(c for c in final.dialogue_voice_cues if c.line_id==target.id)
                room=next(r for r in final.rooms if r.name==target.room)
                code=scummc_room_source(room,dialogue_voice_cues=final.dialogue_voice_cues)
                self.assertIn("startSound("+cue.sound_id+")",code)
                # The single-line normal editor is equally able to assign it.
                self.assertEqual(edit_dialogue_voice(restored,target.id,final.default_voice_language,cue.sound_id),restored)

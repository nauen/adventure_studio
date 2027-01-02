"""Chapter milestones use the native guarded inventory-success path."""
import unittest
from adventure_studio.story import Chapter, Scene, Item, Puzzle, Story
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_service import append_story_chapter
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.scumm_project import canonical_json, parse_document, VoiceLineStep
from adventure_studio import studio_sequences as seq

class RewardStagingTest(unittest.TestCase):
    def test_story_reward_staging_retains_native_rule_and_finale(self):
        story=Story((Chapter('First','First','Find evidence'),),
                    (Scene('Study','First','Study','A desk'),),
                    (), (Item('Key','Key','A key','Study'),),
                    (Puzzle('Read','Found the evidence','Study',('Key',),target_label='Desk'),),
                    'Study','Read')
        edited=append_story_chapter(canonical_story_json(story),'Study','Second','Signal','Send help',
            'SignalRoom','Signal room','A brass transmitter','Evidence','Proof of distress',
            'Radio stairs','Stairs to transmitter','Transmitter','Send signal','Help is coming.')
        from adventure_studio.story_document import parse_story_document
        raw=canonical_json(compile_story_to_scumm(parse_story_document(edited.story_json)))
        old=parse_document(raw)
        choices=seq.story_reward_staging_choices(raw)
        self.assertEqual(len(choices),1)
        self.assertIn('Evidence',choices[0][0])
        result,identity=seq.stage_story_reward(raw,choices[0][1],'We must send a signal!')
        new=parse_document(result)
        self.assertEqual(old.rooms,new.rooms)
        self.assertEqual(new.interaction_sequences[:len(old.interaction_sequences)],old.interaction_sequences)
        step=new.interaction_sequences[-1]
        self.assertEqual((step.room,step.hotspot_id,step.verb,step.use_item_id),('Study','DoorLocalRead','Use','Key'))
        self.assertEqual(step.steps,(VoiceLineStep(None,'We must send a signal!',None),))
        self.assertEqual(seq.stage_story_reward(result,choices[0][1],'No duplicate'),(result,identity))
        self.assertEqual(parse_document(seq.compose_story_project(edited.story_json,result)),new)
        with self.assertRaises(ValueError):
            seq.stage_story_reward(raw,'SignalRoom|DoorLocalSecondGoal|Use|item:SecondEvidence','No')
if __name__=='__main__': unittest.main()

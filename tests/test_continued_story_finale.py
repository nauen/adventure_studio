"""A real chapter append must preserve a previously authored ending's staging."""
import unittest
from adventure_studio.story import Chapter, Scene, Item, Puzzle, Story
from adventure_studio.story_document import canonical_story_json,parse_story_document
from adventure_studio.studio_service import append_story_chapter,add_local_puzzle
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.scumm_project import canonical_json,parse_document,VoiceLineStep,DelayStep,EndGameStep
from adventure_studio.studio_sequences import compose_story_project,promote_story_finale
from adventure_studio.studio_scene_block import prepare_scene_block
from adventure_studio.studio_project import canonical_studio_project,parse_studio_project

class ContinuedFinaleTest(unittest.TestCase):
    def setUp(self):
        self.story=canonical_story_json(Story((Chapter('First','First','Find evidence'),),
            (Scene('Study','First','Study','A desk'),),(),(Item('Key','Key','A key','Study'),),
            (Puzzle('Read','Found the evidence','Study',('Key',),target_label='Desk'),),'Study','Read'))
        self.raw=promote_story_finale(canonical_json(compile_story_to_scumm(parse_story_document(self.story))))
        self.staging=(VoiceLineStep(None,'There it is!',None),DelayStep(1))
        self.raw=prepare_scene_block(self.raw,'Study|DoorLocalRead|Use',0,self.staging).candidate
        self.extended=append_story_chapter(self.story,'Study','Second','Signal','Send help',
            'SignalRoom','Signal room','A brass transmitter','Evidence','Proof of distress',
            'Radio stairs','Stairs to transmitter','Transmitter','Send signal','Help is coming.').story_json

    def test_append_keeps_old_actions_and_new_goal(self):
        old=parse_document(self.raw)
        reopened=compose_story_project(self.extended,self.raw)
        new=parse_document(reopened)
        stage=next(s for s in new.interaction_sequences if s.hotspot_id=='DoorLocalRead')
        self.assertEqual(stage.steps,self.staging)
        self.assertEqual(stage.use_item_id,'Key')
        self.assertFalse(stage.story_finale)
        self.assertFalse(stage.story_generated)
        goal=next(s for s in new.interaction_sequences if s.story_generated)
        self.assertEqual((goal.room,goal.hotspot_id,goal.steps),('SignalRoom','DoorLocalSecondGoal',(EndGameStep(),)))
        old_rule=next(u for r in old.rooms for u in r.use_rules if u.target_id=='DoorLocalRead')
        rule=next(u for r in new.rooms for u in r.use_rules if u.target_id=='DoorLocalRead')
        self.assertEqual((rule.item_id,rule.requires_inventory,rule.response), (old_rule.item_id,old_rule.requires_inventory,old_rule.response))
        self.assertEqual(rule.reward_items,('SecondEvidence',))
        saved=canonical_studio_project(self.extended,reopened)
        story,raw=parse_studio_project(saved)
        self.assertEqual(story,self.extended)
        self.assertEqual(parse_document(raw),new)
        self.assertEqual(canonical_studio_project(story,raw),saved)
        # A completely unrelated goal switch still must not silently discard author work.
        unrelated=add_local_puzzle(self.story,'Study','Different','Drawer','A drawer','Done','Key',True).story_json
        with self.assertRaisesRegex(ValueError,'Schlussregie'):
            compose_story_project(unrelated,self.raw)

    def test_empty_promoted_ending_has_no_extra_scene_to_preserve(self):
        raw=promote_story_finale(canonical_json(compile_story_to_scumm(parse_story_document(self.story))))
        new=parse_document(compose_story_project(self.extended,raw))
        self.assertEqual(len(new.interaction_sequences),1)
        self.assertEqual(new.interaction_sequences[0].hotspot_id,'DoorLocalSecondGoal')

if __name__=='__main__':unittest.main()

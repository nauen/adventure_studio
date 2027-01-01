"""Players receive the reward from the answer they actually chose."""
import unittest
from dataclasses import replace
from adventure_studio.story import compile_story, verify_story
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.studio_service import change_dialogue_next, change_item_giver
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from examples.build_lighthouse_chapter import chapter_story

class DialogueChoiceRewardTest(unittest.TestCase):
    def test_key_only_after_selected_answer(self):
        story=chapter_story()
        story=change_dialogue_next(story,"Work","FennaChart").story_json
        authored=change_item_giver(story,"WorkshopKey","HarborMaster","AskKey").story_json
        model=parse_story_document(authored)
        self.assertIn("talk:HarborMaster:AskKey:0",verify_story(model))
        raw=compose_story_project(authored)
        restored,native=parse_studio_project(canonical_studio_project(authored,raw))
        self.assertEqual(restored,authored)
        room=next(r for r in parse_document(native).rooms if r.name=="Harbor")
        by_id={h.id:h for h in room.hotspots}
        self.assertEqual(by_id["HarborMaster"].talk_rewards,())
        self.assertEqual(by_id["AnswerHarborMaster3"].talk_rewards,("WorkshopKey",))
        self.assertFalse(by_id["AnswerHarborMaster1"].talk_rewards)
        source=scummc_room_source(room)
        answer=source.split("object AnswerHarborMaster3 {",1)[1].split("    object ",1)[0]
        self.assertGreater(answer.index("pickupObject(WorkshopKey,VAR_ROOM);"),answer.index("Nimm Vaters Schluessel."))
        self.assertEqual(source.count("pickupObject(WorkshopKey,VAR_ROOM);"),1)
        hint=source.split("object AnswerHarborMaster1 {",1)[1].split("    object ",1)[0].split("case TalkTo:")[1]
        self.assertIn("Die Karte haengt am Kai.",hint)
        self.assertNotIn("Tobias ist an Bord.",hint)
        self.assertNotIn("pickupObject(WorkshopKey",hint)

    def test_required_reward_cannot_depend_on_itself(self):
        story=parse_story_document(change_item_giver(chapter_story(),"WorkshopKey","HarborMaster","AskKey").story_json)
        locked=replace(story,dialogue_choices=tuple(replace(c,requires_inventory=("WorkshopKey",))
                                                   if c.id=="AskKey" else c for c in story.dialogue_choices))
        with self.assertRaisesRegex(ValueError,"Unplayable story"):
            verify_story(locked)

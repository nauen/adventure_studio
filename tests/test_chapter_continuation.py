"""A new chapter is a reviewed extension, not a second isolated game."""
import unittest
from adventure_studio.story import Chapter, Scene, Item, Puzzle, Story, verify_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_service import append_story_chapter
from adventure_studio.story_to_scumm import compile_story_to_scumm

class ChapterContinuationTest(unittest.TestCase):
    def test_existing_goal_becomes_reward_gate_for_new_chapter(self):
        story=Story((Chapter("First","First","Find the evidence"),),
                    (Scene("Study","First","Study","A desk"),),
                    (), (Item("Key","Key","A key","Study"),),
                    (Puzzle("Read","Found the evidence","Study",("Key",),target_label="Desk"),),
                    "Study","Read")
        raw=canonical_story_json(story)
        edit=append_story_chapter(raw,"Study","Second","The signal","Send help",
            "SignalRoom","Signal room","A brass transmitter",
            "Evidence","Proof of distress","Radio stairs","The stairs lead to the transmitter.",
            "Transmitter","Broadcast the distress signal.","Help is coming.")
        result=parse_story_document(edit.story_json)
        self.assertEqual(story.chapters,result.chapters[:1])
        self.assertEqual(story.scenes,result.scenes[:1])
        self.assertEqual(story.puzzles,result.puzzles[:1])
        self.assertEqual(result.scenes[-1].chapter_id,"Second")
        self.assertEqual(result.items[-1].given_by_puzzle,"Read")
        self.assertEqual(result.puzzles[-2].requires,("SecondEvidence",))
        self.assertEqual(result.puzzles[-2].opens_scene_id,"SignalRoom")
        self.assertEqual(result.puzzles[-1].requires,("SecondEvidence",))
        self.assertEqual(result.final_puzzle_id,"SecondGoal")
        self.assertEqual(edit.report.final_goal_change,("Read","SecondGoal"))
        self.assertTrue(verify_story(result))
        self.assertIsNotNone(compile_story_to_scumm(result))
        self.assertEqual(parse_story_document(raw),story)
        with self.assertRaises(ValueError):
            append_story_chapter(edit.story_json,"SignalRoom","Second","Duplicate","Bad",
                "NewRoom","Test","Room","Evidence","Proof","Stairs","Description",
                "Transmitter","Description","Complete")
if __name__=="__main__": unittest.main()

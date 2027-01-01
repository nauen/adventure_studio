"""New-project story authoring: a new NPC and their first conversation."""
import unittest
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_service import (add_npc_conversation, prepare_proposal,
    accept_proposal, change_item_giver)
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project, author_story_subtitles
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.story import verify_story

class NewNPCConversationTest(unittest.TestCase):
    def test_create_first_character_and_dialogue_in_independent_project(self):
        draft=new_adventure("Die Nachtwache","Mara braucht ein Logbuch.",
            "Kai","Fenna wartet am Kai.","Kajute","Das Logbuch liegt an Bord.",
            "Schluessel","Er oeffnet die Kajutentuer.","Die Nachtwache beginnt.")
        story,native=parse_studio_project(draft)
        before=parse_story_document(story)
        self.assertEqual(before.characters,())
        self.assertEqual(before.dialogues,())
        edit=add_npc_conversation(story,before.starting_scene_id,"Fenna",
            "Fenna","Sie bewacht das Hafenboot.","Mara! Hier ist Vaters Schluessel.")
        proposal=prepare_proposal(story,edit)
        changed=accept_proposal(story,proposal)
        result=parse_story_document(changed)
        self.assertEqual(len(result.characters),1)
        self.assertEqual(len(result.dialogues),1)
        self.assertEqual(len(result.dialogue_nodes),1)
        self.assertEqual(result.dialogue_nodes[0].speaker_id,"Fenna")
        self.assertEqual(result.dialogues[0].entry_node_id,result.dialogue_nodes[0].id)
        self.assertEqual(before.scenes,result.scenes)
        self.assertEqual(before.items,result.items)
        self.assertEqual(before.puzzles,result.puzzles)
        gifted=change_item_giver(changed,before.items[0].id,"Fenna").story_json
        self.assertTrue(verify_story(parse_story_document(gifted)))
        native=compose_story_project(gifted,native)
        saved=canonical_studio_project(gifted,native)
        actual_story,actual_native=parse_studio_project(saved)
        self.assertEqual(actual_story,gifted)
        self.assertEqual(parse_document(actual_native),parse_document(native))
        room=next(r for r in parse_document(actual_native).rooms if r.name==before.starting_scene_id)
        self.assertTrue(any("Hier ist Vaters Schluessel." in line for h in room.hotspots for line in h.talk_lines))
        # Explicit actor binding on the newly created simple conversation
        # must drive the native speaker, not the protagonist's text color.
        positioned = author_story_subtitles(actual_native, room.name, SpeechPlacement(160,18,"center",304))
        room = next(r for r in parse_document(positioned).rooms if r.name == room.name)
        source = scummc_room_source(room, bound_dialogue_actors={"Fenna":"SpeakerFenna"})
        self.assertIn("actorPrintBegin(SpeakerFenna);", source)
        self.assertIn("actorPrintAt(160,18);", source)
        self.assertIn("Mara! Hier ist Vaters Schluessel.", source)
        self.assertIn("pickupObject(", source)

        with self.assertRaises(ValueError):
            add_npc_conversation(changed,before.starting_scene_id,"Fenna","Fenna","Sie wartet.","Hallo.")
        with self.assertRaises(ValueError):
            add_npc_conversation(story,"Unknown","Fenna","Fenna","Sie wartet.","Hallo.")

if __name__=="__main__":unittest.main()

"""One real Story ending becomes a persistent, editable visual finale."""
import unittest
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_service import add_local_puzzle
from adventure_studio.studio_sequences import (compose_story_project, promote_story_finale,
    reset_story_finale, sequence_choices, append_selected_sequence_step, modify_sequence_step)
from adventure_studio.scumm_project import parse_document, DelayStep, EndGameStep


class StoryFinaleTest(unittest.TestCase):
    def test_promoted_local_goal_preserves_required_terminal_and_story(self):
        story, native = parse_studio_project(new_adventure(
            "Nachtwache", "Logbuch retten", "Kai", "Fenna wartet",
            "Kajute", "Hier liegt das Logbuch", "Schluessel",
            "Er oeffnet das Boot", "Die Kajute ist offen."))
        local=add_local_puzzle(story,"GoalKajute","Logbuch","Vaters Truhe",
                               "Vaters Truhe.","Das Logbuch ist gerettet.",
                               "ItemSchluessel",True).story_json
        base=compose_story_project(local,native)
        identity="GoalKajute|DoorLocalLogbuch|Use"
        self.assertNotIn(identity,[key for _,key in sequence_choices(base)])
        editable=promote_story_finale(base)
        self.assertIn(identity,[key for _,key in sequence_choices(editable)])
        updated=append_selected_sequence_step(editable,identity,"Warten",None,None,None,2)
        final=parse_document(updated).interaction_sequences[0]
        self.assertTrue(final.story_finale)
        self.assertFalse(final.story_generated)
        self.assertEqual(final.steps,(DelayStep(2),EndGameStep()))
        with self.assertRaises(ValueError):
            modify_sequence_step(updated,identity,1,"Entfernen")
        saved_story,saved_native=parse_studio_project(canonical_studio_project(local,updated))
        self.assertEqual(saved_story,local)
        self.assertEqual(parse_document(saved_native),parse_document(updated))
        # Moving the Story's goal must never silently discard the authored
        # finale or bypass the new required puzzle.
        changed=add_local_puzzle(local,"StartKai","Hafenkarte","Hafenkarte",
                                  "Vaters Kurs.","Der Kurs stimmt.",
                                  "ItemSchluessel",True).story_json
        with self.assertRaises(ValueError):
            compose_story_project(changed,saved_native)
        reset=reset_story_finale(local,saved_native)
        self.assertEqual(parse_document(reset).interaction_sequences,
                         parse_document(base).interaction_sequences)


if __name__=="__main__":
    unittest.main()

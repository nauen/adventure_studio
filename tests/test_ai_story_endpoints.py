"""The normal AI review must atomically change the playable story endpoints."""
import json
from pathlib import Path
import unittest

from adventure_studio.studio_ai_review import (
    start_review, choices, editable_fields, change_field, check_selection,
    checked_proposal, validate_linked_review)
from adventure_studio.studio_service import accept_proposal
from adventure_studio.story_document import parse_story_document
from adventure_studio.story import verify_story


SOURCE=(Path(__file__).resolve().parents[1]/"examples/mini_story_chain.json").read_text()


def endpoint(field,value):
    return {"op":"set","kind":"story","field":field,"value":value}


def proposal():
    return {"operations":[
        {"op":"put","kind":"scene","entity":{"id":"Street","chapter_id":"intro","title":"Hafenstraße","description":"Der Weg zum Haus ist frei."}},
        {"op":"put","kind":"puzzle","entity":{"id":"ReachHarbor","title":"Zum Hafenhaus","scene_id":"Street","requires":[],"opens_scene_id":"Harbor"}},
        {"op":"put","kind":"item","entity":{"id":"Ledger","name":"Logbuch","description":"Der gesuchte Eintrag.","scene_id":"Archive","role":"pickup"}},
        {"op":"put","kind":"puzzle","entity":{"id":"ReadLedger","title":"Das Logbuch ist gelesen.","scene_id":"Archive","requires":["Ledger"],"opens_scene_id":None,"target_label":"Lesepult","target_description":"Hier kann ich das Logbuch prüfen."}},
        endpoint("starting_scene_id","Street"),endpoint("final_puzzle_id","ReadLedger"),
        {"op":"put","kind":"scene","entity":{"id":"Archive","chapter_id":"intro","title":"NICHT übernehmen","description":"Im Archiv endet die Suche."}}
    ]}


class StoryEndpointReviewTest(unittest.TestCase):
    def test_complete_review_select_and_edit_playable_endpoints(self):
        draft, text=start_review(SOURCE,json.dumps(proposal()))
        self.assertIn("Startszene",text)
        self.assertIn("Harbor → Street",text)
        self.assertIn("OpenArchive → ReadLedger",text)
        self.assertIn("Spielziel",choices(draft)[5][0])
        self.assertEqual(editable_fields(draft,"5"),["value"])
        with self.assertRaises(ValueError):
            check_selection(SOURCE,draft,["4","5"])
        selected=[str(i) for i in range(6)]
        checked=check_selection(SOURCE,draft,selected)
        self.assertEqual(parse_story_document(SOURCE).starting_scene_id,"Harbor")
        corrected=change_field(draft,"5","value","OpenArchive")
        with self.assertRaises(ValueError):
            checked_proposal(SOURCE,corrected,selected,checked)
        story=parse_story_document(accept_proposal(SOURCE,checked_proposal(SOURCE,draft,selected,checked)))
        self.assertEqual(story.starting_scene_id,"Street")
        self.assertEqual(story.final_puzzle_id,"ReadLedger")
        self.assertEqual(next(scene.title for scene in story.scenes if scene.id=="Archive"),"Archiv")
        self.assertIn("solve:ReachHarbor",verify_story(story))
        self.assertEqual(verify_story(story)[-1],"solve:ReadLedger")

    def test_endpoint_only_selection_is_supported_and_requires_review(self):
        # The existing second scene is valid as start only if its reachable path
        # can win; instead select the existing first route as the final goal.
        draft,_=start_review(SOURCE,json.dumps({"operations":[endpoint("final_puzzle_id","OpenCellar")]}))
        checked=check_selection(SOURCE,draft,["0"])
        updated=parse_story_document(accept_proposal(SOURCE,checked_proposal(SOURCE,draft,["0"],checked)))
        self.assertEqual(updated.final_puzzle_id,"OpenCellar")
        self.assertEqual(updated.starting_scene_id,"Harbor")

    def test_linked_authored_finale_conflict_requires_explicit_reset(self):
        from adventure_studio.studio_new_project import new_adventure
        from adventure_studio.studio_project import parse_studio_project
        from adventure_studio.studio_service import add_local_puzzle
        from adventure_studio.studio_sequences import compose_story_project, promote_story_finale, reset_story_finale
        story, native = parse_studio_project(new_adventure(
            "Nachtwache", "Logbuch retten", "Kai", "Fenna wartet",
            "Kajute", "Hier liegt das Logbuch", "Schluessel",
            "Er oeffnet das Boot", "Die Kajute ist offen."))
        local=add_local_puzzle(story,"GoalKajute","Logbuch","Vaters Truhe",
                               "Vaters Truhe.","Das Logbuch ist gerettet.",
                               "ItemSchluessel",True).story_json
        base=compose_story_project(local,native)
        staged=promote_story_finale(base)
        candidate={"operations":[{"op":"put","kind":"puzzle","entity":{
            "id":"Hafenkarte","title":"Der Kurs stimmt.","scene_id":"StartKai",
            "requires":["ItemSchluessel"],"opens_scene_id":None,
            "target_label":"Hafenkarte","target_description":"Vaters Kurs."}},
            endpoint("final_puzzle_id","Hafenkarte")]}
        draft,_=start_review(local,json.dumps(candidate))
        checked=check_selection(local,draft,["0","1"])
        # Before and at commit: existing cinematic staging is protected.
        with self.assertRaisesRegex(ValueError,"Schlussregie"):
            validate_linked_review(checked.proposal,staged,True)
        reset=reset_story_finale(local,staged)
        self.assertIs(validate_linked_review(checked.proposal,reset,True),checked.proposal)
        with self.assertRaisesRegex(ValueError,"Schlussregie"):
            validate_linked_review(checked.proposal,staged,True)

    def test_invalid_or_duplicate_endpoint_is_never_an_edit(self):
        for entries in (
            [endpoint("starting_scene_id","Missing")],
            [endpoint("final_puzzle_id",True)],
            [endpoint("filename","/tmp/evil")],
            [endpoint("final_puzzle_id","OpenArchive"),endpoint("final_puzzle_id","OpenCellar")],
            [{**endpoint("final_puzzle_id","OpenArchive"),"execute":"ignored?"}],
        ):
            with self.subTest(entries=entries),self.assertRaises(ValueError):
                start_review(SOURCE,json.dumps({"operations":entries}))


if __name__=="__main__":unittest.main()

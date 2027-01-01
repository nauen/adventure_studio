"""An independently reviewed KI story needs no manually seeded adventure."""
import json
from pathlib import Path
import unittest

from adventure_studio.studio_ai_review import (start_new_review, check_new_selection,
    checked_new_proposal, choices, change_field, generate_new_review)
from adventure_studio.studio_new_project import new_story_project
from adventure_studio.story import verify_story
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_project import parse_studio_project

REPLY=(Path(__file__).resolve().parents[1]/"examples/ai_new_adventure/reviewed-outline.json").read_text()


class NewKIProjectTests(unittest.TestCase):
    def test_complete_new_story_review_and_edit_without_existing_story(self):
        review,details=start_new_review(REPLY)
        self.assertIn("Startszene",details)
        self.assertIn("Werkraum",details)
        self.assertIn("AimTelescope",details)
        labels=choices(review)
        selected=[key for _,key in labels[:-1]]
        with self.assertRaises(ValueError):
            check_new_selection(review,selected[:-1])
        checked=check_new_selection(review,selected)
        edited=change_field(review,"0","title","Das letzte Sternzeichen")
        # A real changed field invalidates the previously checked draft.
        edited=change_field(edited,"2","title","Sternkuppel")
        with self.assertRaises(ValueError):
            checked_new_proposal(edited,selected,checked)
        approved=checked_new_proposal(edited,selected,check_new_selection(edited,selected))
        saved=new_story_project(approved.edit.story_json)
        story_raw,native=parse_studio_project(saved)
        story=parse_story_document(story_raw)
        self.assertEqual(story.starting_scene_id,"Werkraum")
        self.assertEqual(story.final_puzzle_id,"AimTelescope")
        self.assertEqual(next(s.title for s in story.scenes if s.id=="Kuppel"),"Sternkuppel")
        self.assertNotIn("NichtUebernehmen",{i.id for i in story.items})
        self.assertNotIn("FirstGoal",{p.id for p in story.puzzles})
        self.assertEqual(verify_story(story)[-1],"solve:AimTelescope")
        self.assertIn("solve:OpenDome",verify_story(story))

    def test_provider_receives_only_the_new_idea_and_explicit_empty_context(self):
        seen=[]
        def provider(system,user):
            seen.append((system,json.loads(user)))
            return REPLY
        draft,_=generate_new_review("Mara richtet das Teleskop auf den Kometen",provider)
        self.assertIn("NEUES PROJEKT",seen[0][0])
        self.assertEqual(seen[0][1],{"story":None,"request":"Mara richtet das Teleskop auf den Kometen"})
        self.assertEqual(draft.base_json,"")

    def test_unplayable_or_executable_new_proposal_is_not_a_project(self):
        ops=json.loads(REPLY)["operations"]
        for invalid in (
            ops[:11], ops+ [{"op":"delete","kind":"scene","id":"Old"}],
            ops+ [{"op":"set","kind":"story","field":"starting_scene_id","value":"Other"}],
            ops+ [{"op":"put","kind":"script","entity":{"id":"untrusted","code":"exit()"}}],
        ):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                start_new_review(json.dumps({"operations":invalid}))

    def test_multiple_new_story_rooms_can_be_painted_sequentially(self):
        from adventure_studio.studio_scene_artwork import prepare_scene_artwork
        from adventure_studio.studio_scene_asset import bind_scene_image, validate_scene_assets
        from adventure_studio.scumm_project import parse_document
        from PIL import Image
        from io import BytesIO
        review,_=start_new_review(REPLY)
        proposal=check_new_selection(review,[key for _,key in choices(review)[:-1]])
        story,raw=parse_studio_project(new_story_project(proposal.proposal.edit.story_json))
        def png(rgb):
            buf=BytesIO(); Image.new("RGB",(640,180),rgb).save(buf,"PNG");return buf.getvalue()
        first,second=png((79,81,91)),png((176,122,53))
        a=prepare_scene_artwork(raw,"Werkraum",first,176,(),False).project
        linked=bind_scene_image(story,a,"Werkraum",first,"First original")
        before={r.name:r for r in parse_document(a).rooms}
        self.assertTrue(before["Kuppel"].authored_background)
        b=prepare_scene_artwork(a,"Kuppel",second,168,(),False).project
        after={r.name:r for r in parse_document(b).rooms}
        self.assertEqual(before["Werkraum"].pixels,after["Werkraum"].pixels)
        self.assertEqual(before["Werkraum"].palette,after["Werkraum"].palette[:len(before["Werkraum"].palette)])
        self.assertNotEqual(before["Kuppel"].pixels,after["Kuppel"].pixels)
        both=bind_scene_image(linked,b,"Kuppel",second,"Second original")
        validate_scene_assets(parse_story_document(both),parse_document(b).rooms)
        with self.assertRaises(ValueError):
            prepare_scene_artwork(b,"Werkraum",second,176,(),False)

if __name__=="__main__":unittest.main()


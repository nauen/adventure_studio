"""An independently reviewed KI story needs no manually seeded adventure."""
import json
from dataclasses import replace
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

    def test_reused_hero_does_not_remove_the_new_storys_generated_speaker(self):
        from adventure_studio.scumm_project import parse_document, canonical_json
        review,_=start_new_review(REPLY)
        selected=[key for _,key in choices(review)[:-1]]
        story_raw=check_new_selection(review,selected).proposal.edit.story_json
        _,native_raw=parse_studio_project(new_story_project(story_raw))
        base=parse_document(native_raw)
        from tempfile import TemporaryDirectory
        from PIL import Image
        from adventure_studio.studio_actors import create_costume, set_ego_costume
        with TemporaryDirectory() as work:
            png=Path(work)/"hero.png"
            Image.new("RGBA",(16,24),(180,70,30,255)).save(png)
            old=set_ego_costume(create_costume(native_raw,str(png),"ExistingHero",True),"ExistingHero")
        hero=next(c for c in parse_document(old).costumes if c.name=="ExistingHero")
        _,new_raw=parse_studio_project(new_story_project(story_raw,old,True))
        new=parse_document(new_raw)
        self.assertEqual(new.actors,base.actors)
        self.assertEqual(new.costumes,(*base.costumes,hero))
        self.assertEqual(new.ego_costume,hero.name)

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

if __name__=="__main__":unittest.main()

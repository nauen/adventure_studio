"""Copy a named editable costume, not a reconstruction of compiled COST."""
from dataclasses import replace
import unittest

from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_costume import CostumeAsset,CostumeFrame,CostumeAnimation,CostumeDirection
from adventure_studio.scumm_project import parse_document,canonical_json
from adventure_studio.studio_service import add_npc_conversation,change_item_giver
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_actors import add_actor,set_actor_talk_target
from adventure_studio.studio_editable_costume import editable_costume_choices,prepare_editable_costume_copy,adopt_editable_costume_copy

class EditableCostumeCopyTest(unittest.TestCase):
    def setUp(self):
        def project(title):
            return new_adventure(title,"Ein Schlüssel öffnet den Raum.","Kai","Am Kai.",
                "Kajute","Zielraum","Schluessel","Die Tür öffnen","Die Tür ist offen.")
        source_story,source_native=parse_studio_project(project("Lighthouse"))
        palette=tuple([(0,0,0)]*17+[(100,60,30),(180,140,100),(30,40,50)]+[(0,0,0)]*28)
        a=CostumeFrame("Stand",3,2,bytes([0,1,0,2,3,2]),-1,-1)
        b=CostumeFrame("Hand",3,2,bytes([0,2,0,1,3,3]),-1,-1,advance_x=1)
        stand=CostumeAnimation("stand",tuple(CostumeDirection(d,("Stand",)) for d in "NESW"),12)
        hand=CostumeAnimation("KeyTalk",tuple(CostumeDirection(d,("Stand","Hand","Stand"),loop=False) for d in "NESW"),36)
        self.original=CostumeAsset("Fenna",palette,(a,b),(stand,hand),mirror_west=True)
        old=parse_document(source_native)
        self.source=canonical_studio_project(source_story,canonical_json(replace(old,costumes=(self.original,))))
        story,raw=parse_studio_project(project("Sternzeichen"))
        start=parse_story_document(story).starting_scene_id
        story=add_npc_conversation(story,start,"Fenna","Fenna","Sie wartet.","Nimm den Schlüssel.").story_json
        story=change_item_giver(story,parse_story_document(story).items[0].id,"Fenna").story_json
        raw=compose_story_project(story)
        # A destination already has an established editable native actor.
        # The two-room legacy fixture does not automatically make one, so
        # create it using the ordinary native authoring model.
        doc=parse_document(raw)
        raw=canonical_json(replace(doc,costumes=(*doc.costumes,replace(self.original,name="ExistingFenna"))))
        raw=add_actor(raw,"SpeakerFenna","ExistingFenna",start,150,132,"W","Fenna")
        raw=set_actor_talk_target(raw,"SpeakerFenna",start,"Fenna")
        self.target=canonical_studio_project(story,raw)
        self.story,self.raw=parse_studio_project(self.target)

    def test_explicit_named_copy_keeps_all_editable_tracks_and_destination_actor(self):
        before=parse_document(self.raw)
        self.assertIn("Fenna",[value for _,value in editable_costume_choices(self.source)])
        draft=prepare_editable_costume_copy(self.raw,self.source,"Fenna","FennaKopie","SpeakerFenna")
        self.assertIn("KeyTalk",draft.summary)
        self.assertEqual(parse_document(self.raw),before)
        copied=adopt_editable_costume_copy(self.raw,self.source,"Fenna","FennaKopie","SpeakerFenna",draft.ticket)
        changed=parse_document(copied)
        self.assertEqual(changed.costumes[:-1],before.costumes)
        self.assertEqual(changed.costumes[-1],replace(self.original,name="FennaKopie"))
        self.assertEqual(changed.actors[0],replace(before.actors[0],costume="FennaKopie"))
        self.assertEqual(replace(changed,costumes=before.costumes,actors=before.actors),before)
        reopened_story,reopened=parse_studio_project(canonical_studio_project(self.story,copied))
        self.assertEqual(reopened_story,self.story)
        self.assertEqual(parse_document(reopened),changed)

    def test_duplicate_and_stale_review_fail_without_mutation(self):
        draft=prepare_editable_costume_copy(self.raw,self.source,"Fenna","FennaKopie",None)
        with self.assertRaises(ValueError):
            adopt_editable_costume_copy(self.raw,self.source,"Fenna","AndereKopie",None,draft.ticket)
        copied=adopt_editable_costume_copy(self.raw,self.source,"Fenna","FennaKopie",None,draft.ticket)
        self.assertEqual(parse_document(copied).actors,parse_document(self.raw).actors)
        with self.assertRaises(ValueError):
            prepare_editable_costume_copy(copied,self.source,"Fenna","fennakopie",None)
        with self.assertRaises(ValueError):
            adopt_editable_costume_copy(copied,self.source,"Fenna","FennaKopie",None,draft.ticket)

if __name__=="__main__":unittest.main()

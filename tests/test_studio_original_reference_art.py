"""One basic new-room-paint/hero/NPC workflow from the existing PF fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_shared_artwork import ArtSource,prepare_shared_artwork,apply_shared_artwork
from adventure_studio.studio_hero_sheet import prepare_hero_sheet,adopt_hero_sheet
from adventure_studio.studio_sequences import dialogue_animation_lines,edit_dialogue_animation
from adventure_studio.studio_standing_npc import prepare_standing_npc,adopt_standing_npc

ART=Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter"


class StudioOriginalReferenceArtTests(unittest.TestCase):
    def test_new_directional_npc_is_bound_without_replacing_the_player(self):
        assets = ART.parent / "ai_new_adventure" / "expansion"
        with TemporaryDirectory() as tmp:
            story,native=parse_studio_project(author_project(EXAMPLE.read_text(),Path(tmp)))
            original=parse_document(native)
            actor=next(a for a in original.actors if a.room=="Office")
            walk=(assets/"jonas-walk-original.png").read_bytes()
            talk=(assets/"jonas-talk-original.png").read_bytes()
            reviewed=prepare_hero_sheet(native,"NewArchivist",walk,talk,30,44,
                                        create_new=True,gesture_column=True,actor_id=actor.id)
            saved=adopt_hero_sheet(native,"NewArchivist",walk,talk,30,44,reviewed.ticket,
                                   create_new=True,gesture_column=True,actor_id=actor.id)
            restored_story,restored=parse_studio_project(canonical_studio_project(story,saved))
            result=parse_document(restored)
            self.assertEqual(restored_story,story)
            self.assertEqual(result.ego_costume,original.ego_costume)
            self.assertEqual(tuple(a for a in result.actors if a.id!=actor.id),
                             tuple(a for a in original.actors if a.id!=actor.id))
            from dataclasses import replace
            self.assertEqual(next(a for a in result.actors if a.id==actor.id),
                             replace(actor,costume="NewArchivist"))
            new=next(c for c in result.costumes if c.name=="NewArchivist")
            self.assertEqual(len(new.frames),28)
            self.assertEqual({a.name for a in new.animations},{"init","walk","stand","talk_start","talk_stop","gesture"})
            self.assertEqual(result.rooms,original.rooms)
            # Directly selecting the sheet's real directional gesture must not
            # replace regular talk_start or fail the historic slot-24 guard.
            label,line=next((label,line) for label,line in dialogue_animation_lines(restored)
                            if label.startswith(actor.id+" / "))
            bound=edit_dialogue_animation(restored,line,"gesture",True)
            authored=parse_document(bound)
            cue=next(c for c in authored.dialogue_animation_cues if c.line_id==line)
            costume=next(c for c in authored.costumes if c.name==new.name)
            extra=next(a for a in costume.animations if a.name==cue.animation)
            imported=next(a for a in new.animations if a.name=="gesture")
            self.assertGreaterEqual(extra.index,28)
            self.assertEqual(extra.directions,imported.directions)
            self.assertEqual(costume.animations[:-1],new.animations)
            self.assertEqual(costume.frames,new.frames)
            self.assertEqual(authored.actors,result.actors)
            self.assertEqual(authored.rooms,result.rooms)
            self.assertEqual(edit_dialogue_animation(bound,line,"gesture",True),bound)

    def test_large_painting_and_new_figures_keep_existing_story(self):
        with TemporaryDirectory() as tmp:
            story,native=parse_studio_project(author_project(EXAMPLE.read_text(),Path(tmp)))
            original=parse_document(native)
            sources=[ArtSource("Office",(ART/"boat-cabin-original.png").read_bytes(),fit_background=True)]
            reviewed=prepare_shared_artwork(native,sources)
            self.assertEqual(reviewed.images[0].fitted.size,(320,200))
            paint=apply_shared_artwork(native,sources,reviewed.ticket)
            walk=(ART/"mara-walk-original.png").read_bytes()
            talk=(ART/"mara-talk-original.png").read_bytes()
            hero=prepare_hero_sheet(paint,"OriginalInvestigator",walk,talk,30,44,create_new=True)
            self.assertEqual(hero.count,24)
            hero_native=adopt_hero_sheet(paint,"OriginalInvestigator",walk,talk,30,44,hero.ticket,create_new=True)
            npc_source=(ART/"fenna-stand-original.png").read_bytes()
            npc=prepare_standing_npc(hero_native,"AssistantCoat",npc_source,1,4,False)
            final_native=adopt_standing_npc(hero_native,"AssistantCoat",npc_source,1,4,False,npc.ticket)
            restored_story,restored=parse_studio_project(canonical_studio_project(story,final_native))
            result=parse_document(restored)
            self.assertEqual(restored_story,story)
            self.assertEqual(result.ego_costume,"OriginalInvestigator")
            self.assertEqual(len(next(c for c in result.costumes if c.name=="AssistantCoat").frames),4)
            self.assertEqual(result.actors,original.actors)
            self.assertEqual(result.interaction_sequences,original.interaction_sequences)
            self.assertEqual(result.rooms[0].pixels,parse_document(paint).rooms[0].pixels)

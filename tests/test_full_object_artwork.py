"""Artwork and hitbox grow together without losing the underlying native exit."""
from io import BytesIO
from pathlib import Path
import unittest
from PIL import Image
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import compose_story_project
from examples.build_lighthouse_chapter import chapter_story

class FullObjectArtworkTest(unittest.TestCase):
    def test_existing_door_states_share_authored_size(self):
        from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
        story=chapter_story()
        native=compose_story_project(story)
        original=parse_document(native)
        room=next(r for r in original.rooms if r.name=="Harbor")
        door=next(h for h in room.hotspots if h.id=="Door")
        # A representative enlarged state includes its old approach point.
        x,y=(door.x-8)//8*8,door.y-8
        source=Image.new("RGBA",(32,32),(30,45,65,255))
        buf=BytesIO(); source.save(buf,format="PNG")
        reviewed=prepare_full_object_artwork(native,"Harbor","Door",x,y,32,32,True,(buf.getvalue(),))
        result=parse_document(reviewed.project)
        new=next(h for h in result.rooms[0].hotspots if h.id=="Door")
        self.assertEqual((new.x,new.y,new.width,new.height),(x,y,32,32))
        self.assertEqual(new.exit_destination,door.exit_destination)
        self.assertEqual(new.image_walk_offset(1),(door.x-x,door.y-y))
        self.assertEqual(result.rooms[0].pixels,room.pixels)
        self.assertEqual(result.rooms[0].use_rules,room.use_rules)
        _, reopened=parse_studio_project(canonical_studio_project(story,reviewed.project))
        self.assertEqual(parse_document(reopened),result)

    def test_new_pickup_reuses_full_authored_palette_and_keeps_size(self):
        from dataclasses import replace
        from adventure_studio.scumm_project import canonical_json
        from adventure_studio.studio_service import add_room_item, change_position
        from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
        story=chapter_story()
        original=parse_document(compose_story_project(story))
        palette=original.rooms[0].palette
        palette=(*palette,*tuple((i,i//2,40) for i in range(256) if (i,i//2,40) not in palette)[:256-len(palette)])
        full=replace(original,rooms=tuple(replace(r,palette=palette,authored_background=True) for r in original.rooms))
        native=canonical_json(full)
        added=add_room_item(story,"Harbor","NewClue","Zettel","Ein Hinweis.","pickup").story_json
        added=change_position(added,"NewClue",50,60).story_json
        generated=compose_story_project(added,native)
        self.assertTrue(all(r.palette==palette for r in parse_document(generated).rooms))
        self.assertTrue(all(r.pixels==before.pixels for r,before in zip(parse_document(generated).rooms,full.rooms)))
        source=Image.new("RGBA",(24,16),(220,150,55,255))
        buf=BytesIO();source.save(buf,format="PNG")
        with self.assertRaisesRegex(ValueError,"8-Pixel-Streifen"):
            prepare_full_object_artwork(generated,"Harbor","NewClue",50,60,24,16,False,(buf.getvalue(),))
        reviewed=prepare_full_object_artwork(generated,"Harbor","NewClue",48,60,24,16,False,(buf.getvalue(),))
        result=parse_document(reviewed.project)
        _, reopened=parse_studio_project(canonical_studio_project(added,reviewed.project))
        self.assertEqual(parse_document(reopened),result)
        new=next(h for h in result.rooms[0].hotspots if h.id=="NewClue")
        self.assertEqual((new.x,new.y,new.width,new.height),(48,60,24,16))
        self.assertEqual(new.image_walk_offset(1),(2,0))
        from adventure_studio.studio_sequences import author_hotspot_position
        with self.assertRaisesRegex(ValueError,"8-Pixel-Streifen"):
            author_hotspot_position(reviewed.project,"Harbor","NewClue",51,60)

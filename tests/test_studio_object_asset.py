"""One basic original item and one original puzzle state through linked authoring."""
from dataclasses import replace
from io import BytesIO
from hashlib import sha256
import json
import unittest
from PIL import Image, ImageDraw

from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_object_asset import (object_image_request, object_room_reference,
    bind_object_images, release_object_images, object_image_digest, crop_transparent_object)
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork, adopt_full_object_artwork

def png(image):
    out=BytesIO();image.save(out,format="PNG");return out.getvalue()

def setup():
    s,r=parse_studio_project(new_adventure("Objekte","Oeffne die Kajute","Kai","Ein alter Kai",
        "Kajute","Eine Kajute","Schluessel","Er oeffnet die Kajute","Die Kajute ist offen."))
    doc=parse_document(r);room=next(a for a in doc.rooms if a.name==parse_story_document(s).starting_scene_id)
    item=next(h for h in room.hotspots if h.pickup)
    door=next(h for h in room.hotspots if h.exit_destination)
    return s,r,room,item,door

class StoryObjectArtworkTests(unittest.TestCase):
    def test_original_inventory_crop_and_provenance(self):
        story,raw,room,item,door=setup()
        original=Image.new("RGBA",(300,200));ImageDraw.Draw(original).rectangle((90,70,210,130),fill=(255,200,30,255))
        self.assertEqual(crop_transparent_object(original).size,(121,61))
        data=png(original)
        x,y=item.x//8*8,item.y
        args=(raw,room.name,item.id,x,y,24,16,False,(data,))
        req=json.loads(object_image_request(story,raw,room.name,item.id,(x,y,24,16)))
        self.assertEqual(req["target_kind"],"item")
        checked=prepare_full_object_artwork(*args,crop_alpha=True)
        self.assertNotEqual(prepare_full_object_artwork(*args).project,checked.project)
        new=adopt_full_object_artwork(*args,checked.ticket,crop_alpha=True)
        with self.assertRaises(ValueError):
            adopt_full_object_artwork(*args,checked.ticket,crop_alpha=False)
        newstory=bind_object_images(story,new,room.name,item.id,(data,),"Original")
        ref=parse_story_document(newstory).assets[0];self.assertIn(sha256(data).hexdigest(),ref.source_id)
        saved=canonical_studio_project(newstory,new);s,r=parse_studio_project(saved)
        self.assertEqual(s,newstory);self.assertEqual(canonical_studio_project(s,r),saved)
        with self.assertRaises(ValueError):
            canonical_studio_project(newstory,raw)
        self.assertEqual(release_object_images(newstory,new,room.name,item.id),story)
        self.assertEqual(parse_document(raw).rooms[0].pixels,parse_document(new).rooms[0].pixels)

    def test_puzzle_mask_and_reference_preserve_surrounding_room(self):
        story,raw,room,item,door=setup()
        x,y=door.x//8*8,door.y
        background_index=room.pixels[(y+7)*room.geometry.room_width+x+7]
        background=room.palette[background_index]
        contrast=max(room.palette,key=lambda rgb:sum((a-b)**2 for a,b in zip(rgb,background)))
        self.assertNotEqual(background,contrast)
        data=png(Image.new("RGB",(16,16),contrast))
        request=json.loads(object_image_request(story,raw,room.name,door.id,(x,y,16,16)))
        self.assertEqual(request["target_kind"],"puzzle")
        self.assertEqual(object_room_reference(raw,room.name,door.id,(x,y,16,16)).size,(96,96))
        mask="4,4; 11,4; 11,11; 4,11"
        review=prepare_full_object_artwork(raw,room.name,door.id,x,y,16,16,True,(data,),edit_polygons=mask)
        changed=parse_document(review.project);r=next(a for a in changed.rooms if a.name==room.name)
        h=next(h for h in r.hotspots if h.id==door.id)
        base=h.image_state(1).pixels;solved=h.image_state(2).pixels
        self.assertTrue(any(a!=b for a,b in zip(base,solved)))
        self.assertTrue(all(a==b for i,(a,b) in enumerate(zip(base,solved)) if not (4<=i%16<=11 and 4<=i//16<=11)))
        self.assertEqual(room.pixels,r.pixels)
        linked=bind_object_images(story,review.project,room.name,door.id,(data,),"Originalzustand")
        self.assertEqual(parse_story_document(linked).assets[0].digest,object_image_digest(r,h))
        self.assertEqual(parse_studio_project(canonical_studio_project(linked,review.project))[0],linked)
        with self.assertRaises(ValueError):
            canonical_studio_project(linked,raw)
        self.assertEqual(release_object_images(linked,review.project,room.name,door.id),story)

if __name__=="__main__":unittest.main()

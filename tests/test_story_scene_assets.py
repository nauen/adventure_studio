"""The linked authoring document must carry the actual approved room resource."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import unittest

from adventure_studio.image_pipeline import IndexedImage
from adventure_studio.scumm_project import parse_document
from adventure_studio.story import AssetRef
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_sequences import compose_story_project

SOURCE=(Path(__file__).resolve().parents[1]/"examples/ai_story_chapter/watch-hut-source.png").read_bytes()
ROOM="GoalKajute"

def source_project():
    story,native=parse_studio_project(new_adventure(
        "Wachbuch", "Finde den sicheren Kurs", "Kai", "Fenna wartet",
        "Kajute", "Ein Funkgerät steht am Fenster", "Schluessel",
        "Er oeffnet die Kajute", "Die Kajute ist offen."))
    return story,native

class BoundSceneAssetTests(unittest.TestCase):
    def setUp(self):
        self.story,self.native=source_project()
        self.painted=prepare_scene_artwork(self.native,ROOM,SOURCE,200,(),True).project
        room=next(r for r in parse_document(self.painted).rooms if r.name==ROOM)
        asset=IndexedImage(room.pixels,room.palette[:max(room.pixels)+1],
                           room.geometry.room_width,room.geometry.room_height,"original")
        self.ref=AssetRef("KajuteBackground","scene",ROOM,"background",
                          "Anbieter-PNG sha256:"+sha256(SOURCE).hexdigest(),asset.digest)
        self.model=parse_story_document(self.story)

    def test_confirmed_scene_asset_roundtrips_with_its_actual_native_image(self):
        linked=canonical_story_json(replace(self.model,assets=(self.ref,)))
        saved=canonical_studio_project(linked,self.painted)
        story,native=parse_studio_project(saved)
        self.assertEqual(parse_story_document(story).assets,(self.ref,))
        self.assertEqual(parse_document(native),parse_document(self.painted))
        self.assertEqual(canonical_studio_project(story,native),saved)
        with self.assertRaises(ValueError):
            compile_story_to_scumm(parse_story_document(story))

    def test_story_request_and_explicit_reviewed_resource_are_one_linked_authoring_path(self):
        from adventure_studio.studio_scene_asset import scene_image_request, bind_scene_image, release_scene_image
        request=json.loads(scene_image_request(self.story,self.native,ROOM))
        self.assertEqual((request["scene_id"],request["width"],request["height"]),(ROOM,320,200))
        self.assertIn("Funkgerät",request["description"])
        self.assertEqual((request["normal_gameplay_viewport_width"],request["visible_stage_height"]),(320,144))
        self.assertIn("y=0 bis 143",request["art_direction"])
        self.assertFalse(parse_story_document(self.story).assets)
        reviewed=bind_scene_image(self.story,self.painted,ROOM,SOURCE,"Externes Original")
        ref=parse_story_document(reviewed).assets[0]
        self.assertEqual(ref.digest,self.ref.digest)
        self.assertIn(sha256(SOURCE).hexdigest(),ref.source_id)
        self.assertEqual(canonical_studio_project(reviewed,self.painted),
                         canonical_studio_project(*parse_studio_project(canonical_studio_project(reviewed,self.painted))))
        with self.assertRaises(ValueError):
            bind_scene_image(reviewed,self.painted,ROOM,SOURCE,"Anderes Bild")
        restored=release_scene_image(reviewed,ROOM)
        self.assertEqual(restored,self.story)
        self.assertEqual(parse_document(compose_story_project(restored,self.painted)),parse_document(self.painted))

    def test_wrong_or_missing_bound_room_image_must_not_export(self):
        linked=canonical_story_json(replace(self.model,assets=(self.ref,)))
        with self.assertRaises(ValueError):
            compose_story_project(linked,self.native)
        altered=canonical_story_json(replace(self.model,assets=(replace(self.ref,digest="0"*64),)))
        with self.assertRaises(ValueError):
            canonical_studio_project(altered,self.painted)

if __name__=="__main__":unittest.main()

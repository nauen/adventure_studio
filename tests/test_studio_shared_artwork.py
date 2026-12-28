"""One actual chapter palette-fit witness, from original paintings and props."""
from io import BytesIO
from pathlib import Path
import unittest
from dataclasses import replace

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_shared_artwork import ArtSource, apply_shared_artwork, prepare_shared_artwork
from examples.build_lighthouse_chapter import chapter_story
from examples.lighthouse_chapter.motion import native_brush_rows
from examples.lighthouse_chapter.art import object_image


def png(image):
    stream=BytesIO(); image.save(stream,format='PNG'); return stream.getvalue()


def chapter_sources(raw, keep=False):
    doc=parse_document(raw)
    files=Path(__file__).resolve().parents[1]/'examples'/'lighthouse_chapter'
    sources=[]
    for name,file,objid in [('Harbor','hafen.png','WorkshopKey'),('Workshop','werkstatt.png','BrokenFuse')]:
        room=next(r for r in doc.rooms if r.name==name)
        with Image.open(files/file) as im: picture=native_brush_rows(im.convert('RGB'))
        item=next(h for h in room.hotspots if h.id==objid)
        sources.extend((ArtSource(name,png(picture),keep_cycle_pixels=keep and name=='Harbor'),
                        ArtSource(name,png(object_image(picture,item,objid)),objid)))
    return sources


class StudioSharedArtworkTest(unittest.TestCase):
    def test_actual_harbor_workshop_and_original_pickups_share_palette(self):
        story=chapter_story(); raw=compose_story_project(story); old=parse_document(raw)
        sources=chapter_sources(raw); review=prepare_shared_artwork(raw,sources)
        out=apply_shared_artwork(raw,sources,review.ticket)
        _,restored=parse_studio_project(canonical_studio_project(story,out))
        # The regular save re-renders story-generated answer buttons for the
        # new palette; authored artwork and data must still survive it.
        self.assertEqual(restored,compose_story_project(story,out))
        new=parse_document(out); harbor,workshop,*rest=new.rooms
        self.assertEqual(harbor.palette,workshop.palette)
        self.assertEqual(harbor.palette[:len(old.rooms[0].palette)],old.rooms[0].palette)
        self.assertLessEqual(len(harbor.palette),247)
        self.assertEqual(tuple(replace(r,palette=p.palette,authored_background=p.authored_background) for r,p in zip(rest,old.rooms[2:])),old.rooms[2:])
        self.assertTrue(all(r.palette==harbor.palette for r in rest))
        from adventure_studio.scumm_assets import _align_inventory_icon_palettes
        _,icons=_align_inventory_icon_palettes(new.rooms)
        self.assertNotIn("WorkshopKey",icons)
        self.assertEqual(new.actors,old.actors)
        self.assertEqual(new.interaction_sequences,old.interaction_sequences)
        for room,previous in zip(new.rooms[:2],old.rooms[:2]):
            self.assertEqual(room.walkboxes,previous.walkboxes)
            self.assertEqual(room.geometry,previous.geometry)
            name='WorkshopKey' if room.name=='Harbor' else 'BrokenFuse'
            obj=next(h for h in room.hotspots if h.id==name)
            prev=next(h for h in previous.hotspots if h.id==name)
            self.assertNotEqual(obj.sprite_pixels,prev.sprite_pixels)
            self.assertEqual(obj.image_state(1).masks,prev.image_state(1).masks)
            self.assertEqual(tuple(h for h in room.hotspots if h.id!=name),tuple(h for h in previous.hotspots if h.id!=name))
        saved=parse_document(restored)
        for room,expected in zip(saved.rooms,new.rooms):
            self.assertEqual(room.palette,expected.palette)
            self.assertEqual(room.pixels,expected.pixels)
            self.assertEqual(tuple(h for h in room.hotspots if h.authored_sprite),tuple(h for h in expected.hotspots if h.authored_sprite))
        self.assertTrue(all(f.mean_error==0 for f in review.images if f.source.object_id))
        with self.assertRaises(ValueError):
            apply_shared_artwork(raw,list(reversed(sources)),review.ticket)

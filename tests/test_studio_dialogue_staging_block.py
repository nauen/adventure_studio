"""One reviewed dialogue plus original full-screen shot workflow."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from PIL import Image,ImageDraw
from adventure_studio.studio_scene_block import KINDS,EGO_SPEAKER,build_staging_step
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND,import_fullscreen_overlay
from adventure_studio.scumm_speech_placement import SpeechPlacement

class DialogueStagingBlockTests(unittest.TestCase):
    def test_speakers_and_existing_visible_room_caption_placement(self):
        placement=SpeechPlacement(160,18,"center",304)
        self.assertIn("Gesprochene Zeile",KINDS)
        a=build_staging_step("Gesprochene Zeile","SpeakerClara",None,None,None,None,
                             subtitle="Wir entscheiden gemeinsam.",speech_placement=placement)
        b=build_staging_step("Gesprochene Zeile",EGO_SPEAKER,None,None,None,None,
                             subtitle="Ich bleibe bis morgen.",speech_placement=placement)
        self.assertEqual((a.actor_id,b.actor_id),("SpeakerClara",None))
        self.assertEqual((a.placement,b.placement),(placement,placement))
        self.assertIsNone(a.sound_id); self.assertIsNone(b.sound_id)
        with self.assertRaises(ValueError):
            build_staging_step("Gesprochene Zeile",EGO_SPEAKER,None,None,None,None,subtitle=" ")

    def test_unprocessed_large_art_is_fit_and_preserved(self):
        with TemporaryDirectory() as work:
            p=Path(work)/"original.png"
            source=Image.new("RGB",(1586,992),(15,30,80))
            ImageDraw.Draw(source).rectangle((220,250,1240,740),fill=(234,175,60));source.save(p)
            h=sha256(p.read_bytes()).hexdigest()
            a=build_staging_step(SCREEN_OVERLAY_KIND,None,None,None,None,6,overlay_path=p)
            self.assertEqual(a,import_fullscreen_overlay(p,6))
            self.assertEqual((a.x,a.y,a.width,a.height,a.seconds),(0,0,320,200,6))
            self.assertEqual(sha256(p.read_bytes()).hexdigest(),h)
            self.assertEqual(Image.frombytes("RGBA",(320,200),a.rgba).getpixel((160,100)),(234,175,60,255))
            self.assertEqual(Image.frombytes("RGBA",(320,200),a.rgba).getpixel((20,20)),(15,30,80,255))

    def test_fullscreen_shot_expands_native_virtual_screen_then_restores_it(self):
        from adventure_studio.studio_screen_overlay import ScreenOverlayStep
        from adventure_studio.scumm_screen_overlay import show_screen_overlay
        shot = ScreenOverlayStep("shot.png", 0, 0, 2, 320, 200, bytes((50, 60, 70, 255))*64000)
        self.assertTrue(shot.is_fullscreen)
        source = show_screen_overlay(shot.symbol, 0, 0, 2, "", width=320, height=200,
                                     return_bounds=(0, 144))
        self.assertLess(source.index("setScreen(0, 200)"), source.index("enqueueObject"))
        self.assertLess(source.index("enqueueObject"), source.index("setScreen(0, 144)"))
        self.assertIn("ResRoom::ASRedrawActiveVerbs();", source)
        ordinary = show_screen_overlay("Prop", 8, 8, 2, "", width=16, height=16)
        self.assertNotIn("setScreen", ordinary)

    def test_read_only_fullscreen_colors_can_be_shared_with_a_costume(self):
        from dataclasses import replace
        from adventure_studio.scumm_costume import CostumeAsset,CostumeFrame,CostumeDirection,CostumeAnimation
        from adventure_studio.scumm_project import ActorAsset,InteractionSequence,_align_costume_room_palettes
        from adventure_studio.studio_screen_overlay import ScreenOverlayStep
        from test_palette_demo import PaletteDemoTests
        game=PaletteDemoTests.game()
        room=game.rooms[0]
        palette=tuple(room.palette)+tuple((120,i,40) for i in range(len(room.palette),255))
        pixels=bytes(17+i%238 for i in range(len(room.pixels)))
        room=replace(room,pixels=pixels,palette=palette,authored_background=True)
        rgb=palette[100]
        cost=CostumeAsset("SharedCoat",tuple([(0,0,0)]*17+[rgb]+[(0,0,0)]*30),
            (CostumeFrame("Pose",1,1,b"\x01",0,0),),
            (CostumeAnimation("stand",tuple(CostumeDirection(d,("Pose",)) for d in "NESW"),12),))
        shot=ScreenOverlayStep("shared.png",0,0,1,1,1,bytes((*rgb,255)))
        sequence=InteractionSequence(room.name,"Door","LookAt",(shot,))
        doc=replace(game,rooms=(room,*game.rooms[1:]),costumes=(cost,),
            actors=(ActorAsset("Clara",cost.name,room.name,40,90),),
            interaction_sequences=(*game.interaction_sequences,sequence))
        rooms,packed=_align_costume_room_palettes(doc)
        self.assertEqual(packed[0].export_palette_slots[1],100)
        self.assertEqual(rooms[0].palette,room.palette)
        self.assertEqual(rooms[0].pixels,room.pixels)

    def test_new_fullscreen_fit_does_not_consume_free_costume_slots(self):
        from dataclasses import replace
        from adventure_studio.studio_screen_overlay import overlay_indices
        from test_palette_demo import PaletteDemoTests
        game=PaletteDemoTests.game();room=game.rooms[0]
        palette=tuple(room.palette)+tuple((70,i,60) for i in range(len(room.palette),255))
        room=replace(room,palette=palette,pixels=bytes(48+i%199 for i in range(len(room.pixels))),authored_background=True)
        with TemporaryDirectory() as work:
            p=Path(work)/"original.png"
            # Exact color of a genuinely unused palette index, needed for COST.
            Image.new("RGB",(1586,992),palette[20]).save(p)
            free=import_fullscreen_overlay(p,6)
            self.assertEqual(set(overlay_indices(free,room.palette)),{20})
            fit=import_fullscreen_overlay(p,6,room=room)
            indices=set(overlay_indices(fit,room.palette))
            self.assertTrue(indices)
            self.assertTrue(indices<=set(room.pixels))
            self.assertNotIn(20,indices)

if __name__=="__main__":unittest.main()

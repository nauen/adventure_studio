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

if __name__=="__main__":unittest.main()

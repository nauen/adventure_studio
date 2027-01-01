"""A real classic COST palette list addresses room indices past 47."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_costume import CostumeAsset,CostumeFrame,CostumeDirection,CostumeAnimation,costume_source
from adventure_studio.scumm_project import ActorAsset,_align_costume_room_palettes,canonical_json,parse_document,export_document
from test_palette_demo import PaletteDemoTests

class RoomCostumePaletteTest(unittest.TestCase):
    def test_two_detailed_costumes_do_not_share_an_artificial_31_color_bank(self):
        game=PaletteDemoTests.game()
        room=game.rooms[0]
        def costume(name,base):
            palette=tuple([(0,0,0)]*17+[(base,i,200-i) for i in range(24)]+[(0,0,0)]*7)
            frame=CostumeFrame("Pose",24,1,bytes(range(1,25)),-12,0)
            return CostumeAsset(name,palette,(frame,),
                (CostumeAnimation("stand",tuple(CostumeDirection(d,("Pose",)) for d in "NESW"),12),))
        a,b=costume("CoatA",211),costume("CoatB",212)
        project=replace(game,costumes=(a,b),actors=(ActorAsset("First",a.name,room.name,40,90),ActorAsset("Second",b.name,room.name,60,90)))
        project=parse_document(canonical_json(project))
        rooms,packed=_align_costume_room_palettes(project)
        self.assertEqual(tuple(r.pixels for r in rooms),tuple(r.pixels for r in project.rooms))
        self.assertEqual(tuple(r.hotspots for r in rooms),tuple(r.hotspots for r in project.rooms))
        self.assertEqual(tuple(p.frames for p in packed),(a.frames,b.frames))
        for c in packed:
            self.assertIsNotNone(c.export_palette_slots)
            self.assertEqual(len(c.export_palette_slots),32)
            for i in range(1,25):
                self.assertEqual(rooms[0].palette[c.export_palette_slots[i]],c.palette[c.palette_first+i])
        self.assertGreater(max(packed[1].export_palette_slots),47)
        self.assertTrue(costume_source(packed[1]).startswith("palette(16,"))
        with TemporaryDirectory() as work:
            export_document(project,Path(work))
            self.assertEqual((Path(work)/"CoatB.scost").read_text().splitlines()[0],costume_source(packed[1]).splitlines()[0])
        self.assertEqual(parse_document(canonical_json(project)),project)


    def test_explicit_costume_fit_preserves_full_room_and_unrelated_actors(self):
        from adventure_studio.studio_costume_palette_fit import prepare_costume_palette_fit, adopt_costume_palette_fit
        game=PaletteDemoTests.game()
        room=game.rooms[0]
        palette=tuple(list(room.palette)+[(0,0,0)]*(48-len(room.palette))+[(70,i,60) for i in range(199)])
        pixels=bytes(48+i%199 for i in range(len(room.pixels)))
        room=replace(room,pixels=pixels,palette=palette,authored_background=True)
        def costume(name,base):
            palette=tuple([(0,0,0)]*17+[(base,i,200-i) for i in range(20)]+[(0,0,0)]*11)
            frame=CostumeFrame("Pose",20,1,bytes(range(1,21)),-10,0)
            return CostumeAsset(name,palette,(frame,),
                (CostumeAnimation("stand",tuple(CostumeDirection(d,("Pose",)) for d in "NESW"),12),))
        a,b=costume("CoatA",211),costume("CoatB",212)
        project=replace(game,rooms=(room,*game.rooms[1:]),costumes=(a,b),
                        actors=(ActorAsset("First",a.name,room.name,40,90),ActorAsset("Second",b.name,room.name,60,90)))
        raw=canonical_json(project);before=parse_document(raw)
        with self.assertRaisesRegex(ValueError,"no free COST"):
            _align_costume_room_palettes(before)
        review=prepare_costume_palette_fit(raw,b.name)
        self.assertEqual(len(review.changes),1)
        self.assertIn("1 Farbplatz",review.summary)
        self.assertEqual(parse_document(raw),before)
        with self.assertRaises(ValueError):
            adopt_costume_palette_fit(raw,a.name,review.ticket)
        adopted=adopt_costume_palette_fit(raw,b.name,review.ticket)
        after=parse_document(adopted)
        self.assertEqual(after.rooms,before.rooms)
        self.assertEqual(after.actors,before.actors)
        self.assertEqual(after.costumes[0],before.costumes[0])
        self.assertEqual(replace(after.costumes[1],palette=b.palette),b)
        self.assertNotEqual(after.costumes[1].palette,b.palette)
        rooms,packed=_align_costume_room_palettes(after)
        self.assertEqual(tuple(r.pixels for r in rooms),tuple(r.pixels for r in after.rooms))
        self.assertFalse(prepare_costume_palette_fit(adopted,b.name).changes)

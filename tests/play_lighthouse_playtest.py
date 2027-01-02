"""Representative native regressions for the four real #1092 Lighthouse complaints.

Uses stock ScummVM game-window clicks and pixels, never a project-side runner.
The existing complete rescue replay is still required on the resulting export.
"""
from pathlib import Path
from zipfile import ZipFile
import json,os,subprocess,sys,time
from PIL import Image,ImageChops
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_dialogue_probe import _capture,_click,_walk_click

def play(archive,output):
    output.mkdir(parents=True,exist_ok=True);data=output/'game';data.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for name in ('tentacle.000','tentacle.001','project.json','monster.sou','tentacle.sou'):
            if name in z.namelist():(data/name).write_bytes(z.read(name))
    model=parse_document((data/'project.json').read_text());rooms={r.name:r for r in model.rooms};harbor=rooms['Harbor']
    choices=[h for h in harbor.hotspots if h.id.startswith('AnswerHarborMaster')]
    bank=next(c for c in harbor.palette_cycles if c.name=='Brandung')
    at=lambda x,y:(192+2*x,184+2*y)
    def close(a,b):return max(abs(x-y) for x,y in zip(a,b))<=9
    def rgb(room,x,y):return room.palette[room.pixels[y*room.geometry.room_width+x]]
    def frame(label):
        _capture(output,label)
        return Image.open(output/f'scummvm-{label}.png').convert('RGB')
    def scroll(im,room=harbor,menu=False):
        # Answer graphics cover the upper 72 rows, so use lower fixed painting
        # features for the active menu; exclude the walking strip and actor bodies.
        points=[(x,y) for x in range(13,307,23) for y in ((78,90,103) if menu else (22,36,49))]
        actual=[im.getpixel(at(x,y)) for x,y in points]
        candidates=range(0,room.geometry.room_width-319,8)
        def score(off):return sum(close(p,rgb(room,x+off,y)) for p,(x,y) in zip(actual,points))
        best=max(candidates,key=score)
        return best if score(best)>=.65*len(points) else None
    def wait(label,predicate,seconds=25):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            assert proc.poll() is None
            im=frame(label)
            if predicate(im):return im
            time.sleep(.28)
        raise AssertionError(f'Native milestone absent: {label}')
    def click(xy,delay=.3):_click(*xy);time.sleep(delay)
    def delta(a,b,bounds):return sum(max(v)>15 for v in ImageChops.difference(a.crop(bounds),b.crop(bounds)).getdata())
    def pan(right,target):
        for i in range(7):
            _walk_click(*at(310 if right else 10,133));time.sleep(2.2)
            im=frame('hafen-kamerafahrt');off=scroll(im)
            if off is not None and (off>=target if right else off<=target):return im,off
        raise AssertionError(f'Camera did not reach target {target}')
    def menu_matches(im):
        # A clipped row cannot pass a whole-row score: both left-aligned text
        # ink and body must match the complete viewport-fixed native bitmap.
        for h in choices:
            bitmap=h.image_state(1).pixels
            matches=lambda ids: sum(close(im.getpixel(at(h.x+i%h.width,h.y+i//h.width)),harbor.palette[bitmap[i]]) for i in ids)>=.75*len(ids)
            fg=[i for i in range(len(bitmap)) if bitmap[i]!=bitmap[0] and i%h.width<60]
            assert fg
            if not matches(fg) or not matches(range(len(bitmap))):return False
        return True
    def surf(im,off,label):
        region=[(x-off,y) for x in range(off,off+320) for y in range(74,113) if bank.first<=harbor.pixels[y*640+x]<=bank.last]
        assert len(region)>250,(label,len(region),off)
        frames=[]
        for i in range(12):frames.append(frame(label+'-phase'));time.sleep(.07+i%3*.037)
        change=sum(len({f.getpixel(at(x,y)) for f in frames})>2 for x,y in region)
        assert change>=.7*len(region),(label,change,len(region))
        images=[f.crop((*at(0,72),*at(320,114))) for f in frames]
        images[0].save(output/(label+'.gif'),save_all=True,append_images=images[1:],duration=145,loop=0,disposal=2)
        return change
    env={**os.environ,'SDL_AUDIODRIVER':'dummy'}
    with (output/'scummvm.log').open('w') as log:
        proc=subprocess.Popen(['scummvm','--subtitles','--no-aspect-ratio','--scale-factor=2','--config='+str(output/'scummvm.ini'),'--path='+str(data),'tentacle'],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            im=wait('hafen-start',lambda f:scroll(f)==0,40)
            left=surf(im,0,'brandung-links');im,off=pan(True,320);right=surf(im,off,'brandung-rechts')
            im,off=pan(False,0)
            # Pan just past the view's left origin before talking; Fenna remains
            # within the viewport, unlike a synthetic camera-only test fixture.
            im,off=pan(True,16);assert 16<=off<180
            npc=next(a for a in model.actors if a.id=='SpeakerHarborMaster')
            click((330,560));click(at(npc.x-off,109))
            menu=wait('dialog-auswahl-rechts-gescrollt',menu_matches,60)
            visible_origin=scroll(menu,menu=True)
            assert visible_origin is not None and visible_origin>8,visible_origin
            inv=(536,505,830,580)
            for i,h in enumerate(choices):
                before=menu
                _walk_click(*at(h.x+38,h.y+10))
                reply=wait(f'dialog-antwort-{i+1}',lambda f:not menu_matches(f),20)
                if i<2:
                    assert delta(before,reply,inv)<40,'A clue must not give the key'
                    menu=wait(f'dialog-zurueck-{i+1}',menu_matches,60)
                    assert (scroll(menu,menu=True) or 0)>8
                else:
                    key=wait('schluessel-erhalten',lambda f:delta(before,f,inv)>65,45)
                    # No unpainted room rectangle should be drawn in the native
                    # inventory. Compare unchanged background corners in the
                    # actual key slot, not a PNG alone.
                    item=next(h for h in harbor.hotspots if h.id=='WorkshopKey')
                    assert item.object_background_key==0 and 0 in item.sprite_pixels
                    empty=(552,520)
                    candidates=[(empty[0]-14+2*(j%16),empty[1]-14+2*(j//16)) for j,v in enumerate(item.sprite_pixels) if v==0]
                    assert sum(close(key.getpixel(p),before.getpixel(p)) for p in candidates)>=.75*len(candidates)
            # The normal workshop door interactions and face/foot scale are
            # then exercised again by play_lighthouse_chapter on this ZIP.
            (output/'playtest-feedback-native.json').write_text(json.dumps({'passed':True,'engine':'unchanged stock ScummVM','animated_left_native_pixels':left,'animated_right_native_pixels':right,'scrolled_dialogue_origin':visible_origin,'all_three_rows_native_clicked':True,'transparent_key_native':True},indent=2))
        except BaseException:
            if proc.poll() is None:frame('failure')
            raise
        finally:
            if proc.poll() is None:proc.terminate();proc.wait(timeout=6)

if __name__=='__main__':play(Path(sys.argv[1]),Path(sys.argv[2]))

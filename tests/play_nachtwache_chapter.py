"""Play the separate authored prologue using only unmodified ScummVM input."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile
from array import array
from PIL import Image, ImageChops
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_dialogue_probe import _capture, _click, _walk_click

def play(archive, output):
    output.mkdir(parents=True,exist_ok=True)
    data=output/"game";data.mkdir(exist_ok=True)
    with ZipFile(archive) as source:
        for name in ("tentacle.000","tentacle.001","project.json"): (data/name).write_bytes(source.read(name))
    model=parse_document((data/"project.json").read_text())
    assert model.ego_costume=="MaraVoss"
    start,goal=model.rooms
    assert (start.name,goal.name)==("StartKai","GoalKajute") and start.authored_background and goal.authored_background
    key=next(h for h in start.hotspots if h.pickup)
    door=next(h for h in start.hotspots if h.exit_destination==goal.name)
    def frame(label):
        _capture(output,label)
        return Image.open(output/f"scummvm-{label}.png").convert("RGB")
    def at(x,y): return 192+2*x,184+2*y
    def rgb(room,x,y): return room.palette[room.pixels[y*room.geometry.room_width+x]]
    def close(a,b):return max(abs(x-y) for x,y in zip(a,b))<=9
    sites={r.name:[(x,y) for x in range(10,310,7) for y in range(20,78,6)
                  if not close(rgb(start,x,y),rgb(goal,x,y))] for r in (start,goal)}
    def is_room(im,r):return sum(close(im.getpixel(at(x,y)),rgb(r,x,y)) for x,y in sites[r.name])>.78*len(sites[r.name])
    def await_frame(label,condition,seconds=25):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            assert process.poll() is None
            im=frame(label)
            if condition(im):return im
            time.sleep(.28)
        raise AssertionError(f"Native prologue milestone absent: {label}")
    def click(xy):
        _click(*xy);time.sleep(.32)
    def different(a,b,region):
        return sum(1 for c in ImageChops.difference(a.crop(region),b.crop(region)).getdata() if max(c)>15)
    def verify_art(im,r):
        for left in range(0,320,8):
            sample=[(x,y) for x in range(left,left+8,2) for y in range(18,51,3)]
            assert sum(close(im.getpixel(at(x,y)),rgb(r,x,y)) for x,y in sample)>.75*len(sample), f"Torn art {r.name} {left}"
    pcm=output/"scummvm-audio.pcm"
    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())}
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen(["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2",
                "--config="+str(output.resolve()/"scummvm.ini"),"--path="+str(data.resolve()),"tentacle"],
                stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            before=await_frame("nachtwache-kai",lambda im:is_room(im,start),40)
            verify_art(before,start)
            _walk_click(*at(door.x+8,door.y+8));time.sleep(4)
            locked=frame("nachtwache-boot-geschlossen")
            assert is_room(locked,start),"The entrance did not require the key"
            # Listen beyond original 11.9 seconds while still waiting on the quay.
            time.sleep(13);begin=pcm.stat().st_size;time.sleep(13);end=pcm.stat().st_size
            inv=(536,505,830,580)
            before=frame("nachtwache-vor-schluessel")
            click((328,506));click(at(key.x+8,key.y+8))
            await_frame("nachtwache-schluessel",lambda im:different(before,im,inv)>65 and is_room(im,start))
            click((408,506));click((552,520));click(at(door.x+8,door.y+8))
            time.sleep(3)
            if is_room(frame("nachtwache-aufgeschlossen"),start):
                _walk_click(*at(door.x+8,door.y+8))
            arrive=await_frame("nachtwache-kajute",lambda im:is_room(im,goal))
            verify_art(arrive,goal)
            time.sleep(2);frame("nachtwache-ende")
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=6)
    with pcm.open("rb") as f:
        for offset in range(begin,end-88200,88200):
            f.seek(offset);samples=array("h");samples.frombytes(f.read(88200))
            assert sum(abs(s)>512 for s in samples)>1024,"The room ambience fell silent"
    pcm.unlink()
    (output/"completed.json").write_text(json.dumps({"passed":True,"engine":"stock ScummVM","new_independent_project":True,"locked_before_key":True,"key_picked_up":True,"goal_room_reached":True,"original_art_undamaged":True,"continuous_music":True}))
if __name__=="__main__":play(*map(Path,sys.argv[1:]))

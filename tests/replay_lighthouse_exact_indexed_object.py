"""Observe two native keyed patterns from byte-exact BMP and PNG Studio exports."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_object_background_key import compose_object_indices
from adventure_studio.scumm_project import parse_document
from opaque_object_smap_probe import read_named_object_smap


def read_case(evidence):
    browser=json.loads((evidence/"browser-exact-object-image.json").read_text())
    output=evidence/"game"
    output.mkdir(exist_ok=True)
    names=("tentacle.000","tentacle.001")
    with ZipFile(evidence/"adventure.zip") as bundle:
        for name in (*names,"game-goal.json","story.json","project.json"):
            (output/name).write_bytes(bundle.read(name))
    hashes={n:sha256((output/n).read_bytes()).hexdigest() for n in names}
    assert browser["passed"] and hashes==browser["linked_sha256"]
    exported=parse_document((output/"project.json").read_text())
    room=next(r for r in exported.rooms if r.name=="Harbor")
    note=next(h for h in room.hotspots if h.id=="HarborNote")
    assert note.indexed_sprite_states==(1,) and note.object_background_key==2
    assert note.sprite_pixels.count(2)==note.sprite_pixels.count(24)==98
    assert room.palette[2]==room.palette[24]
    object_id,size,indices=read_named_object_smap((output/"tentacle.001").read_bytes(),b"Notiz",1)
    assert object_id==browser["object_id"] and size==(16,16)
    assert indices==compose_object_indices(room,note,1,2)
    assert sha256(indices).hexdigest()==browser["native_indices_sha256"]

    expected=[room.palette[i] for i in indices]
    changed={k for k,i in enumerate(note.sprite_pixels) if i==2}
    alias={k for k,i in enumerate(note.sprite_pixels) if i==24}
    border=set(range(256))-changed-alias
    x0=192+(note.x//8)*16
    y0=184+note.y*2
    with (evidence/"stock-exact-indexed-object.log").open("w") as log:
        proc=subprocess.Popen(["scummvm",f"--path={output.resolve()}",
                               f"--config={evidence.resolve()/'object-slot.ini'}","tentacle"],
                              stdout=log,stderr=subprocess.STDOUT,
                              env={**os.environ,"SDL_AUDIODRIVER":"dummy"})
        counts=[0,0,0]
        try:
            until=time.monotonic()+55
            while time.monotonic()<until and proc.poll() is None:
                image=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                actual=[image.getpixel((x0+2*x+1,y0+2*y+1)) for y in range(16) for x in range(16)]
                counts=[sum(close_rgb(actual[i],expected[i],6) for i in group)
                        for group in (changed,alias,border)]
                if counts==[98,98,60]:
                    image.save(evidence/"native-exact-indexed-object.png")
                    break
                time.sleep(.20)
            else:
                raise AssertionError(f"Native {browser['used_source']} exact object pixels: {counts}")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)
    return output,changed,{"source":browser["used_source"],"linked_sha256":hashes,"counts":counts}


def run(a,b):
    first,mask_a,report_a=read_case(a)
    _,mask_b,report_b=read_case(b)
    assert report_a["source"]=="note_a.bmp" and report_b["source"]=="note_b.png"
    assert mask_a.isdisjoint(mask_b) and len(mask_a|mask_b)==196
    outcome=play_lighthouse(first,a/"gameplay",reward_rgb=(255,220,75),
                            bound_actor_rgb=(195,40,45),bound_actor_region=(192,184,832,472))
    codes=[outcome.get("uninterrupted_native_ending_exit_code"),outcome.get("loaded_native_ending_exit_code")]
    assert outcome["passed"] and codes==[0,0],codes
    (a.parent/"native-exact-object-image.json").write_text(json.dumps({
        "passed":True,"cases":[report_a,report_b],"opposite_half_pixels":len(mask_a|mask_b),
        "bmp_original_ending_exit_codes":codes,
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))

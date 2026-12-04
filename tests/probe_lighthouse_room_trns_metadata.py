"""Isolate upstream room TRNS semantics without claiming a Studio authoring path."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from PIL import ImageGrab

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

SOURCE="ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37"
POINTS=((10,93),(12,104),(10,22),(11,24),(202,110),(14,96),(6,132))


def _walk(chunks):
    for chunk in chunks:
        yield chunk
        yield from _walk(chunk.children)


def _harbor_trns(data):
    decoded=data.translate(bytes(n^0x69 for n in range(256)))
    rooms=[r for r in _walk(parse_chunks(data,xor_key=0x69)) if r.tag=="ROOM"]
    harbor,=[room for room in rooms for hdr in room.find("RMHD")
             if int.from_bytes(decoded[hdr.offset+8:hdr.offset+10],"little")==640]
    trns,=harbor.find("TRNS")
    assert trns.size==10
    return trns.offset+8,decoded[trns.offset+8:trns.end]


def _snapshot(game, report_dir, room):
    targets=[room.palette[room.pixels[y*640+x]] for x,y in POINTS]
    assert set(targets)=={room.palette[0],room.palette[18]}
    game_ini=report_dir/"scummvm.ini"
    with (report_dir/"scummvm.log").open("w") as log:
        proc=subprocess.Popen(["scummvm",f"--path={game.resolve()}",f"--config={game_ini.resolve()}","tentacle"],
                              stdout=log,stderr=subprocess.STDOUT,
                              env={**os.environ,"SDL_AUDIODRIVER":"dummy"})
        try:
            until=time.monotonic()+55
            while time.monotonic()<until and proc.poll() is None:
                image=ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
                colors=[image.getpixel((192+2*x+1,184+2*y+1)) for x,y in POINTS]
                if all(close_rgb(c,wanted,6) for c,wanted in zip(colors,targets)):
                    image.save(report_dir/"harbor.png")
                    return colors
                time.sleep(.20)
            ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(report_dir/"harbor-timeout.png")
            raise AssertionError("The exact rendered Harbor backdrop was not observed.")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)


def run(source, upstream, evidence):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    story,raw=parse_studio_project(source.read_text())
    project=parse_document(compose_story_project(story,raw))
    harbor=next(r for r in project.rooms if r.name=="Harbor")
    assert not project.dialogue_voice_cues and not project.dialogue_animation_cues
    linked={}
    for name,value in (("default",None),("explicit-18",18)):
        case=evidence/name
        build=case/"build"
        resources=build/"resources"
        resources.mkdir(parents=True)
        (build/"project.json").write_text(canonical_json(project))
        export_document(project,resources)
        if value is not None:
            # One source-only upstream research change; do not touch the
            # original Studio snapshot or either linked game's binary.
            source_file=resources/"Harbor.scc"
            body=source_file.read_text()
            start='room Harbor {\n    image = "Harbor.bmp";\n'
            assert body.count(start)==1
            source_file.write_text(body.replace(start,start+f"    trans = {value};\n",1))
        clean=case/"compiler"
        shutil.copytree(upstream,clean)
        linked[name]=compile_story_game(build,clean,case/"game")
        shutil.rmtree(clean)

    compare(source,evidence,linked,harbor)


def resume(source, evidence):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    story,raw=parse_studio_project(source.read_text())
    project=parse_document(compose_story_project(story,raw))
    harbor=next(r for r in project.rooms if r.name=="Harbor")
    linked={name:evidence/name/"game" for name in ("default","explicit-18")}
    expected={
        "default":"4df862a788fad187f18f63771cf7fb99eb83ac87a46a6d4c0522cc8bfcb089ff",
        "explicit-18":"df20824c46ec7db6d18469737064131535dfb584092a14d2fc0d5882447bc0d3",
    }
    for name,value in expected.items():
        assert sha256((linked[name]/"tentacle.001").read_bytes()).hexdigest()==value
        assert sha256((linked[name]/"tentacle.000").read_bytes()).hexdigest()==(
            "b7d4924f0a86d035a5906d548939b53bef716af267d0381dbfede2c4bda71ce7")
    compare(source,evidence,linked,harbor)


def compare(source, evidence, linked, harbor):
    first,second=(linked[k] for k in ("default","explicit-18"))
    assert (first/"tentacle.000").read_bytes()==(second/"tentacle.000").read_bytes()
    before,after=((case/"tentacle.001").read_bytes() for case in (first,second))
    p1,v1=_harbor_trns(before)
    p2,v2=_harbor_trns(after)
    assert p1==p2 and v1==b"\x00\x00" and v2==b"\x12\x00"
    assert len(before)==len(after)
    diffs=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
    assert diffs==[p1],diffs[:20]
    colors_a=_snapshot(first,evidence/"default",harbor)
    colors_b=_snapshot(second,evidence/"explicit-18",harbor)
    assert colors_a==colors_b
    (evidence/"room-trns-metadata-proof.json").write_text(json.dumps({
        "passed":True,"scope":"upstream source-only, ordinary opaque Lighthouse resources",
        "source_sha256":SOURCE,"harbor_trns":[v1.hex(),v2.hex()],
        "changed_linked_byte_offsets":diffs,"tested_world_pixels":POINTS,"visible_rgb":colors_a,
        "linked_default":sha256(before).hexdigest(),"linked_explicit":sha256(after).hexdigest()
    },indent=2)+"\n")


if __name__=="__main__":
    if sys.argv[2]=="--resume":
        resume(Path(sys.argv[1]),Path(sys.argv[3]))
    else:
        run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))

"""Actual native first conversation and dialogue-granted key from a fresh Story."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,os,subprocess,sys,time,wave
import numpy as np
from PIL import ImageGrab,Image
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_role_voices import voice_targets
from adventure_studio.scumm_dialogue_probe import _click,_walk_click
from play_station_narrative import ArtWitness,LEFT,TOP,W,H
from play_lighthouse_chapter import recorded_voice
from professor_audio_witness import assert_source,RATE,FRAME

def play(archive,output):
    output.mkdir(parents=True,exist_ok=True)
    data=output/"game";data.mkdir()
    with ZipFile(archive) as z:
        for name in ("tentacle.000","tentacle.001","project.json"):
            (data/name).write_bytes(z.read(name))
        # Ordinary classic NPC lines may be native VOC SOUN resources. Only
        # extract an external speech bank when the actual exporter supplied one.
        for name in ("tentacle.sou","monster.sou"):
            if name in z.namelist():
                (data/name).write_bytes(z.read(name))
    raw=(data/"project.json").read_text();model=parse_document(raw);w=ArtWitness(model)
    start,goal=model.rooms
    assert (start.name,goal.name)==("StartKai","GoalKajute")
    assert start.authored_background and goal.authored_background and model.ego_costume=="MaraOriginal"
    assert w.actors["SpeakerFenna"].costume=="FennaOriginal" and w.actors["SpeakerFenna"].talk_hotspot=="Fenna"
    targets=voice_targets(raw);assert len(targets)==1 and targets[0].sound_id
    key=next(h for h in start.hotspots if h.pickup)
    assert key.id=="ItemSchluessel"
    door=next(h for h in start.hotspots if h.exit_destination==goal.name)
    sounds={a.id:a.voc for a in model.sound_assets};voc=sounds[targets[0].sound_id]
    pcm=output/"audio.pcm";result={"passed":False}
    def at(xy):return LEFT+2*xy[0],TOP+2*xy[1]
    def click(xy):_click(*at(xy));time.sleep(.32)
    def park():subprocess.run(["xdotool","mousemove","--sync","210","200"],check=True)
    def grab(label):
        im=ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
        im.save(output/f"scummvm-{label}.png")
        return np.asarray(im.convert("RGB"),np.int16)[TOP:TOP+2*H:2,LEFT:LEFT+2*W:2]
    def wait(label,predicate,seconds=32):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline and process.poll() is None:
            im=grab(label)
            if predicate(im):return im
            time.sleep(.2)
        raise AssertionError(f"Native fresh dialogue milestone absent: {label}")
    def mark():return pcm.stat().st_size//FRAME*FRAME if pcm.exists() else 0
    def read(a,b=None):
        with pcm.open("rb") as f:f.seek(a);return f.read((mark() if b is None else b)-a)
    def retain(name,raw):
        with wave.open(str(output/f"{name}.wav"),"wb") as file:
            file.setnchannels(2);file.setsampwidth(2);file.setframerate(RATE);file.writeframes(raw)
    def check_art(im,r):
        left=w.camera(im,r.name);assert left is not None
        # A visible sprite or cursor may overlap a few pixels. Each strip's
        # stable upper painted area must agree with the actual original.
        for off in range(0,320,8):
            assert w.close(im[38:65:3,off:off+8:2],w.back[r.name][38:65:3,left+off:left+off+8:2]).mean()>.65,(r.name,off)
    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())}
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen(["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2",
                "--config="+str(output.resolve()/"scummvm.ini"),"--path="+str(data.resolve()),"tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            im=wait("kai-original",lambda im:w.in_room(im,START) and w.actor(im,"SpeakerFenna",goal=211),40)
            check_art(im,start);assert w.slot(im,key.id) is None
            # The actual authored bar must match the dark warm original style,
            # not the blue/magenta fixture palette.
            assert w.close(im[151:198,270:315],np.array((32,42,51)),5).mean()>.90
            assert np.count_nonzero(w.close(im[156:200,:150],np.array((243,219,183)),8))>60
            result["original_action_bar_visible"]=True
            _walk_click(*at((door.x+door.width//2,door.y+door.height//2)));time.sleep(4);park()
            im=grab("boot-locked-before-dialogue");assert w.in_room(im,START) and w.slot(im,key.id) is None
            # The actual original room theme must still be playing beyond
            # the accepted source length; do not score generic non-silence.
            duration=(len(sounds["StartKaiWache"])-33)/11025
            time.sleep(duration+1);a=mark();time.sleep(6);b=mark()
            audio=read(a,b);retain("kai-music-after-loop",audio)
            result["room_music"]=assert_source(audio,("StartKaiWache",sounds["StartKaiWache"]),())
            before=grab("fenna-before-talk");assert w.actor(before,"SpeakerFenna",goal=211)
            click((55,188))
            xy=at((211,116));subprocess.run(["xdotool","mousemove","--sync",str(xy[0]),str(xy[1])],check=True)
            time.sleep(.65);grab("fenna-hover")
            begin=mark();subprocess.run(["xdotool","click","1"],check=True);time.sleep(.4);park()
            spoken=False;owned=False;until=time.monotonic()+12
            lower=before[70:90]
            while time.monotonic()<until:
                im=grab("fenna-speech-sample")
                if w.close(im[70:90],lower).mean()>.80:
                    bright=(im[:70].min(axis=-1)>150)&(im[:70].max(axis=-1)>210)
                    m=bright&~w.close(im[:70],before[:70],20);m[:16,:20]=False
                    ys,xs=np.nonzero(m)
                    if len(xs)>120 and xs.min()>2 and xs.max()<318:
                        if not spoken:Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-fenna-dialogue.png")
                        spoken=True
                if w.slot(im,key.id) is not None:owned=True
                time.sleep(.16)
            end=mark();actual=read(begin,end);retain("fenna-voice",actual)
            assert spoken,"First dialogue subtitle not visible"
            assert recorded_voice(voc,actual),"First dialogue recording not heard"
            assert owned,"The actual conversation did not grant the inventory key"
            im=grab("gift-inventory");point=w.slot(im,key.id);assert point is not None
            result.update({"new_dialogue_visible":True,"new_dialogue_voice_native":True,"gift_received_only_after_talk":True})
            click((108,160));click(point);click((door.x+door.width//2,door.y+door.height//2));time.sleep(3)
            if w.in_room(grab("boot-unlocked"),START):
                _walk_click(*at((door.x+door.width//2,door.y+door.height//2)))
            arrived=wait("kajute-end",lambda im:w.in_room(im,GOAL),40)
            check_art(arrived,goal);time.sleep(2);grab("goal-final")
            result.update({"locked_before_gift":True,"goal_room_reached":True,"original_art_undamaged":True,"passed":True})
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=8)
            (output/"completed.json").write_text(json.dumps(result,indent=2))
    pcm.unlink(missing_ok=True)
START,GOAL="StartKai","GoalKajute"
if __name__=="__main__":play(*map(Path,sys.argv[1:]))

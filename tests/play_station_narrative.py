"""Play the genuinely illustrated Station 7 export in stock ScummVM.

Use actual painted pixels, costume silhouettes, native camera and state
footprints. The old technical fixture probe stays unchanged.
"""
import json, os, sys, time, subprocess, wave, shutil, threading
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import numpy as np
from PIL import Image, ImageGrab
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_assets import expected_vertical_scale
from adventure_studio.studio_role_voices import voice_targets
from station_audio_witness import StationAudio
from adventure_studio.scumm_dialogue_probe import _click,_walk_click,_push_terminal
from adventure_studio.scumm_save_load_probe import open_native_global_menu,verify_global_menu_ready,verify_save_menu_open

RATE=44100
FRAME=4
LEFT,TOP=192,184
W,H=320,200

class ArtWitness:
    def __init__(self,model):
        self.rooms={r.name:r for r in model.rooms}
        self.objects={h.id:(r,h) for r in model.rooms for h in r.hotspots}
        self.actors={a.id:a for a in model.actors}
        self.costumes={c.name:c for c in model.costumes}
        self.back={}
        for room in model.rooms:
            pal=np.asarray(room.palette,dtype=np.int16)
            self.back[room.name]=pal[np.frombuffer(room.pixels,dtype=np.uint8).reshape(room.geometry.room_height,room.geometry.room_width)]
        self.xx,self.yy=np.meshgrid(np.arange(5,W-4,9),[5,12,24,32])
        self.xx=self.xx.ravel();self.yy=self.yy.ravel()
    @staticmethod
    def close(a,b,t=11):return np.max(np.abs(a-b),axis=-1)<=t
    def camera(self,im,room):
        world=self.back[room]
        lefts=np.arange(world.shape[1]-W+1)
        actual=im[self.yy,self.xx]
        expected=world[self.yy[None,:],self.xx[None,:]+lefts[:,None]]
        scores=self.close(expected,actual[None,:]).mean(axis=1)
        i=int(np.argmax(scores))
        return int(lefts[i]) if scores[i]>=.76 else None
    def in_room(self,im,room):return self.camera(im,room) is not None
    def object_state(self,im,identity,wanted,left=0):
        room,h=self.objects[identity]
        lo=max(h.x,left);hi=min(h.x+h.width,left+W)
        if hi<=lo:return False
        x0=lo-h.x;x1=hi-h.x
        base=self.back[room.name][h.y:h.y+h.height,h.x:h.x+h.width]
        states={0:base}
        palette=np.array(room.palette,dtype=np.int16)
        for n,state in h.image_states():
            indexes=np.frombuffer(state.pixels,dtype=np.uint8).reshape(h.height,h.width)
            image=palette[indexes]
            if h.object_background_key is not None:
                image=np.where((indexes==h.object_background_key)[...,None],base,image)
            states[n]=image
        actual=im[h.y:h.y+h.height,lo-left:hi-left]
        want=states[wanted][:,x0:x1]
        scores=[]
        for n,other in states.items():
            if n==wanted:continue
            other=other[:,x0:x1]
            changed=~self.close(want,other,16)
            if np.count_nonzero(changed)<8:continue
            good=self.close(actual,want)[changed].mean()
            wrong=self.close(actual,other)[changed].mean()
            scores.append(good>=.64 and good-wrong>=.22)
        return bool(scores) and all(scores)
    def slot(self,im,identity):
        room,h=self.objects[identity]
        indexes=np.frombuffer(h.image_state(1).pixels,np.uint8).reshape(h.height,h.width)
        usable=indexes!=(h.object_background_key if h.object_background_key is not None else 0)
        if not usable.any():return None
        ink=np.asarray(room.palette,dtype=np.int16)[indexes][usable]
        best=(0.,None)
        for row in range(2):
            for col in range(4):
                # Road common.scc slots use 20px vertical spacing, not the 16px icon height.
                x,y=160+40*col+(40-h.width)//2,160+20*row
                region=im[y:y+h.height,x:x+h.width][usable]
                score=float(self.close(region,ink).mean())
                if score>best[0]:best=(score,(180+40*col,168+20*row))
        return best[1] if best[0]>=.65 else None
    def actor(self,im,identity,left=0,goal=None,signal_only=False):
        a=self.actors[identity];c=self.costumes[a.costume]
        bg=self.back[a.room][:,left:left+W]
        palette=np.asarray(c.palette,dtype=np.int16)
        mask=None
        if a.initial_zclip:
            z=self.rooms[a.room].zplanes[a.initial_zclip-1]
            mask=np.frombuffer(z.pixels,dtype=np.uint8).reshape(bg.shape[0],self.back[a.room].shape[1])[:,left:left+W]
        frames=[f for f in c.frames if not signal_only or f.id.endswith("Signal")]
        # At a known goal allow the exact anchor and normal native rounding;
        # during motion scan the viewport at two-pixel intervals.
        positions=np.arange(max(10,goal-left-3),min(W-9,goal-left+4)) if goal is not None else np.arange(10,W-9)
        if not len(positions):return None
        best=None
        for f in frames:
            curve=next((v for v in self.rooms[a.room].scale_curves if v.slot==1),None)
            scale=expected_vertical_scale(a.y,y1=curve.y1,scale1=curve.scale1,y2=curve.y2,scale2=curve.scale2) if curve else 255
            if scale!=255:
                image=Image.frombytes("L",(f.width,f.height),f.pixels).resize((max(1,round(f.width*scale/255)),max(1,round(f.height*scale/255))),Image.Resampling.NEAREST)
                pixels=np.asarray(image)
            else:pixels=np.frombuffer(f.pixels,np.uint8).reshape(f.height,f.width)
            dy,dx=np.nonzero(pixels)
            ink=palette[c.palette_first+pixels[dy,dx]]
            dy=dy+a.y+round(f.offset_y*scale/255);dx=dx+round(f.offset_x*scale/255)
            for yoff in (-1,0,1):
                ys=dy+yoff
                xs=positions[:,None]+dx[None,:]
                valid=(xs>=0)&(xs<W)&(ys[None,:]>=0)&(ys[None,:]<144)
                sx=xs.clip(0,W-1);sy=ys.clip(0,143)[None,:]
                under=bg[sy,sx]
                unique=~self.close(under,ink[None,:],16)
                hidden=(mask[sy,sx]!=0) if mask is not None else np.zeros(xs.shape,dtype=bool)
                measurable=valid&unique&~hidden
                count=measurable.sum(axis=1)
                shown=self.close(im[sy,sx],ink[None,:])&measurable
                scores=shown.sum(axis=1)/np.maximum(1,count)
                scores[count<26]=0.
                i=int(np.argmax(scores))
                if scores[i]>=.66 and (best is None or scores[i]>best["score"]):
                    concealed=valid[i]&unique[i]&hidden[i]
                    covered=int(concealed.sum())
                    intact=(float(self.close(im[sy[0],sx[i]],under[i])[concealed].mean()) if covered else 0.)
                    best={"x":int(positions[i]+left),"frame":f.id,"score":float(scores[i]),
                          "visible":int(count[i]),"concealed":covered,"paint_intact":intact}
        return best
    def hero_matches(self,im,room,points):
        c=self.costumes["StationHero"];pal=np.asarray(c.palette,dtype=np.int16)
        curve=next(v for v in self.rooms[room].scale_curves if v.slot==1)
        bg=self.back[room];best=0.
        for x,y in points:
            scale=expected_vertical_scale(y,y1=curve.y1,scale1=curve.scale1,y2=curve.y2,scale2=curve.scale2)
            for f in c.frames:
                image=Image.frombytes("L",(f.width,f.height),f.pixels).resize((max(1,round(f.width*scale/255)),max(1,round(f.height*scale/255))),Image.Resampling.NEAREST)
                pix=np.asarray(image);dy,dx=np.nonzero(pix);ink=pal[c.palette_first+pix[dy,dx]]
                xs=x+dx+round(f.offset_x*scale/255);ys=y+dy+round(f.offset_y*scale/255)
                valid=(xs>=0)&(xs<W)&(ys>=0)&(ys<144)
                xs=xs[valid];ys=ys[valid];ink=ink[valid]
                unique=~self.close(bg[ys,xs],ink,16)
                if unique.sum()<30:continue
                score=float(self.close(im[ys,xs],ink,16)[unique].mean());best=max(best,score)
        return best
    def target(self,identity,left=0):
        _,h=self.objects[identity]
        return min(309,max(10,h.x+h.width//2-left)),h.y+h.height//2


def play(archive,output,skip,checkpoint=None,prior_window=False):
    output.mkdir(parents=True,exist_ok=True)
    data=output/"game";data.mkdir(exist_ok=True)
    with ZipFile(archive) as z:
        for name in ("tentacle.000","tentacle.001","project.json","game-goal.json","tentacle.sou","monster.sou"):
            if name in z.namelist():(data/name).write_bytes(z.read(name))
    model=parse_document((data/"project.json").read_text())
    w=ArtWitness(model)
    assert model.ego_costume=="StationHero"
    assert len(model.rooms)==4 and len(model.interaction_sequences)==9
    cut=next(s for s in model.interaction_sequences if s.hotspot_id=="EvacuationPanel")
    assert cut.skippable and cut.steps[3].x==496 and cut.steps[7].x==472 and cut.steps[4].seconds==2 and cut.steps[11].seconds==4
    carried=["Tool"] if checkpoint else []
    voice_ids={t.id:t.sound_id for t in voice_targets((data/"project.json").read_text())}
    revised=len(w.rooms["Service"].walkboxes)==4
    assert len(voice_ids)==(8 if revised else 7) and all(voice_ids.values())
    audio=StationAudio(model,output/"station-audio.pcm")
    report={"passed":False,"mode":"Escape" if skip else "normal","actor_trace":[],"evacuation_trace":[]}
    def at(xy):return LEFT+2*xy[0],TOP+2*xy[1]
    def click(xy,delay=.16):
        _click(*at(xy));time.sleep(delay)
    def park():subprocess.run(["xdotool","mousemove","210","200"],check=True)
    walk_reference=None
    def action_caption(im):
        return w.close(im[144:156],np.array((246,218,180)),6)
    def walk(identity):
        # Let the previous native verb finish and the native mouse watcher
        # sample the clicked object before parking the cursor. In Airlock
        # use the clear central door point, away from the pilot's costume.
        if identity=="Back4":
            # Actual previous run showed Push still selected after a
            # one-shot key event. Confirm the native Walk caption before
            # moving onto the return portal and clicking it.
            park();time.sleep(.45)
            for _ in range(2):
                subprocess.run(["xdotool","keydown","w"],check=True)
                time.sleep(.25);subprocess.run(["xdotool","keyup","w"],check=True)
                time.sleep(.45)
                current=action_caption(capture("back4-walk-mode"))
                if np.count_nonzero(current ^ walk_reference)<8:break
            else:raise AssertionError("Native Walk verb not selected for return")
            xy=at((128,108))
            subprocess.run(["xdotool","mousemove","--sync",str(xy[0]),str(xy[1])],check=True)
            time.sleep(.4);capture("back4-target")
            subprocess.run(["xdotool","click","1"],check=True)
            time.sleep(.3);capture("back4-clicked");park()
        else:
            _walk_click(*at(w.target(identity)));time.sleep(.16);park()
    def push(identity):
        _push_terminal(*at(w.target(identity)));park()
    def capture(label):
        frame=ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
        frame.save(output/f"scummvm-{label}.png",compress_level=1)
        return np.asarray(frame.convert("RGB"),dtype=np.int16)[TOP:TOP+2*H:2,LEFT:LEFT+2*W:2]
    def wait(label,predicate,seconds=32):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            assert process.poll() is None,label
            im=capture(label)
            if predicate(im):return im
            time.sleep(.17)
        raise AssertionError(f"Native Station milestone absent: {label}")
    def inventory(im):return all((w.slot(im,item) is not None)==(item in carried) for item in ("Tool","Relay","Coolant"))
    def verbs(im):return np.count_nonzero(w.close(im[156:196,10:155],np.array((246,218,180))))>100
    def settled(label,room):
        return wait(label,lambda im:w.in_room(im,room) and inventory(im) and verbs(im))
    def passage(identity,room,label):
        walk(identity);settled(label,room);time.sleep(.4)
    def hold(label,predicate,seconds=3):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            assert process.poll() is None,label
            assert predicate(capture(label)),label
            time.sleep(.23)
    def pickup(identity,room):
        before=clear_text(identity+"-before",room);assert w.object_state(before,identity,1)
        click((68,160));click(w.target(identity));park()
        carried.append(identity)
        if revised and identity=="Tool":
            # The enlarged actor stands in front of the former tool footprint.
            # Prove the exact inventory pixels and pickup caption first,
            # then walk away before inspecting the now empty painted surface.
            wait(identity+"-owned",lambda im:w.in_room(im,room) and inventory(im))
            show_text(identity+"-pickup",room);clear_text(identity+"-pickup-done",room)
            _walk_click(*at((100,141)));park()
            wait(identity+"-origin-empty",lambda im:w.in_room(im,room) and inventory(im) and w.object_state(im,identity,0))
        else:
            wait(identity+"-owned",lambda im:w.in_room(im,room) and inventory(im) and w.object_state(im,identity,0))
            show_text(identity+"-pickup",room);clear_text(identity+"-pickup-done",room)
    def use(item,identity,room,label):
        im=clear_text(label+"-ready",room);point=w.slot(im,item);assert point,item
        click((108,160));click(point);click(w.target(identity));park()
    def repair(im,powered=False,cooled=False):
        return w.in_room(im,"Reactor") and w.object_state(im,"DoorLocalRepairPower",2 if powered else 1) and w.object_state(im,"CoolingPanel",0 if cooled else 1) and inventory(im)
    def denied(item,identity,label):
        use(item,identity,"Reactor",label);hold(label,repair,5)
        clear_text(label+"-feedback-done","Reactor")
    def window(im,phase,opened=False):
        return w.camera(im,"Airlock")==0 and inventory(im) and w.object_state(im,"WindowPanel",phase) and w.object_state(im,"HatchPanel",0 if opened else 1)
    def read_audio(start,end=None):
        with pcm.open("rb") as f:f.seek(start);return f.read((pcm.stat().st_size if end is None else end)-start)
    def audio_mark():return pcm.stat().st_size//FRAME*FRAME if pcm.exists() else 0
    def start_trace():
        # Actual actors traverse the painted room in under two seconds.
        # Acquire independently of input helper sleeps / image matching.
        started=time.monotonic();frames=[];stop=threading.Event();errors=[]
        def sample():
            try:
                while not stop.is_set():
                    frame=ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                    im=np.asarray(frame.convert("RGB"),dtype=np.int16)[TOP:TOP+2*H:2,LEFT:LEFT+2*W:2].copy()
                    frames.append((time.monotonic()-started,audio_mark(),im))
                    stop.wait(.035)
            except BaseException as e:errors.append(e)
        thread=threading.Thread(target=sample,daemon=True);thread.start()
        return started,frames,stop,thread,errors
    def stop_trace(trace):
        _,frames,stop,thread,errors=trace
        stop.set();thread.join(timeout=5)
        assert not thread.is_alive() and not errors,errors
        return frames
    def trace_png(im,name):
        Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/f"scummvm-{name}.png",compress_level=1)
    def peak(start,end=None):
        s=np.frombuffer(read_audio(start,end),"<i2").astype(float)
        return max((np.std(s[i:i+4096]) for i in range(0,len(s)-4095,4096)),default=0.)
    def audio_file(name,start,end):
        with wave.open(str(output/f"{name}.wav"),"wb") as file:
            file.setnchannels(2);file.setsampwidth(2);file.setframerate(RATE);file.writeframes(read_audio(start,end))
    def ink(im,room):
        left=w.camera(im,room)
        if left is None:return np.zeros((70,W),dtype=bool)
        actual=im[:70];background=w.back[room][:70,left:left+W]
        pale=w.close(actual,np.array((246,218,180)),6)|w.close(actual,np.array((212,234,219)),6)
        mask=pale&~w.close(actual,background,20)
        mask[:16,:20]=False # parked native cursor, not a caption
        return mask
    def clear_text(label,room):
        count=0
        def quiet(im):
            nonlocal count
            count=count+1 if w.in_room(im,room) and np.count_nonzero(ink(im,room))<12 and verbs(im) else 0
            return count>=2
        return wait(label,quiet)
    def show_text(label,room):
        im=wait(label+"-caption",lambda im:w.in_room(im,room) and np.count_nonzero(ink(im,room))>=25)
        ys,xs=np.nonzero(ink(im,room))
        assert xs.min()>=5 and xs.max()<315, (label,"caption outside viewport")
        return im
    def spoken(label,key,room,begin,show=True):
        if show:show_text(label,room)
        clear_text(label+"-done",room)
        time.sleep(.25)
        audio.voice(label,voice_ids[key],begin)
    def speak(identity,x,label,key):
        a=w.actors[identity];clear_text(label+"-ready",a.room)
        im=capture(label+"-before")
        assert w.actor(im,identity,goal=x), (identity,"original actor absent")
        begin=audio_mark();click((69,188));click((x,a.y-18));park()
        spoken(label,key,a.room,begin)
    def probe_pilot():
        # A visible-actor click is the required author/player interaction.
        # Save pre-click hover, selected verb, actual click and consecutive
        # frames, and match the actual voice independently of the caption.
        identity="SpeakerPilot";x=194;a=w.actors[identity]
        clear_text("Liv-greeting-ready",a.room)
        im=capture("Liv-greeting-before")
        assert w.actor(im,identity,goal=x), "Original pilot absent"
        click((55,188));time.sleep(.35);capture("Liv-greeting-verb-selected")
        px,py=at((x,a.y-18))
        subprocess.run(["xdotool","mousemove","--sync",str(px),str(py)],check=True)
        time.sleep(.65);capture("Liv-greeting-hover")
        begin=audio_mark();trace=start_trace()
        try:
            subprocess.run(["xdotool","click","1"],check=True)
            time.sleep(.45);capture("Liv-greeting-clicked");park()
            time.sleep(11)
        finally:frames=stop_trace(trace)
        end=audio_mark();audio_file("Liv-greeting",begin,end)
        # Camera identity from stable lower painted landmarks, not rows
        # obscured by the subtitle. Capture every second for review.
        seen=False;last=-1;want=im[70:100].copy();base=im[:70].copy()
        for sec,offset,im in frames:
            if int(sec)!=last:
                last=int(sec);trace_png(im,f"Liv-greeting-second-{last:02d}")
            if w.close(im[70:100],want).mean()<.85:continue
            mask=(w.close(im[:70],np.array((212,234,219)),6)|
                  w.close(im[:70],np.array((246,218,180)),6))&~w.close(im[:70],base,20)
            mask[:16,:20]=False
            ys,xs=np.nonzero(mask)
            if len(xs)>120 and xs.min()>=1 and xs.max()<319 and ys.max()-ys.min()>=10:
                if not seen:trace_png(im,"Liv-greeting-visible")
                seen=True
        heard=True
        try:audio.voice("Liv-greeting",voice_ids["room.airlock.object.pilot.talk.0"],begin,end)
        except AssertionError:heard=False
        report["pilot_caption_visible"]=seen
        report["pilot_voice_match"]=heard
        print("Actual pilot interaction: caption",seen,"voice",heard,flush=True)
        clear_text("Liv-greeting-done","Airlock")
    def room_music(room,long=False,force=False):
        if not force and f"room:{room}" in audio.evidence:return
        clear_text("music-"+room+"-ready",room)
        time.sleep(.7);begin=audio_mark()
        time.sleep(54 if long else 7)
        audio.room(room,begin,begin+6*RATE*FRAME)
        if long:
            audio.room(room,begin+49*RATE*FRAME,begin+53*RATE*FRAME)
            audio.evidence["control_beyond_48_second_source"]=True
    saves=output/"saves";saves.mkdir()
    fonts=sorted(Path("/usr/share/sounds").rglob("*.sf2"));assert fonts,"stock General MIDI SoundFont required"
    args=["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2","--music-driver=fluidsynth",
          "--soundfont="+str(fonts[0]),"--music-volume=255","--config="+str(saves.resolve()/"scummvm.ini"),
          "--savepath="+str(saves.resolve()),"--path="+str(data.resolve())]
    if checkpoint:
        shutil.copyfile(checkpoint,saves/"tentacle.s01")
        args.append("--save-slot=1")
    pcm=output/"station-audio.pcm"
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen([*args,"tentacle"],stdout=log,stderr=subprocess.STDOUT,
            env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())})
        try:
            if checkpoint:
                slot=saves/"tentacle.s01"
                wait("loaded-same-native-checkpoint",lambda im:window(im,1) and w.object_state(im,"EvacuationPanel",1) and w.object_state(im,"LaunchPanel",1))
                # Reload restores the visible native cursor at its saved position;
                # park it in the excluded corner before caption measurement.
                park();time.sleep(.35)
                walk_reference=action_caption(capture("walk-reference"))
            else:
                # Preserve actual early room frames even if the opening
                # caption is missing. Continue independent game/audio gates;
                # the final overall result still requires a visible notice.
                deadline=time.monotonic()+12;observed=False;last=-1;start=time.monotonic()
                while time.monotonic()<deadline and process.poll() is None:
                    elapsed=time.monotonic()-start
                    im=capture("opening-notice-sample")
                    if int(elapsed)!=last:
                        last=int(elapsed);trace_png(im,f"opening-second-{last:02d}")
                    # Fixed 320-pixel Control room: identify actual painted
                    # background below the caption. The caption covers the
                    # usual camera witness's upper sample points.
                    if w.close(im[70:100],w.back["Control"][70:100]).mean()>.90:
                        caption=w.close(im[:40],np.array((212,234,219)),6)&~w.close(im[:40],w.back["Control"][:40],20)
                        caption[:16,:20]=False
                        ys,xs=np.nonzero(caption)
                        if len(xs)>=300 and xs.min()>=1 and xs.max()<319 and ys.max()-ys.min()>=15:
                            observed=True;trace_png(im,"opening-notice-visible");break
                    time.sleep(.10)
                report["opening_notice_visible"]=observed
                print("Actual opening notice witness:",observed,flush=True)
                clear_text("opening-done","Control");settled("control","Control")
                park();time.sleep(.35);walk_reference=action_caption(capture("walk-reference"))
                room_music("Control",long=True)
                passage("Door","Service","service-ready");room_music("Service")
                def ready(im):
                    return w.in_room(im,"Service") and w.object_state(im,"AlarmPanel",1) and w.object_state(im,"StatusPanel",1) and w.actor(im,"SpeakerTechnician",goal=32) and w.actor(im,"SpeakerRobot",goal=288)
                wait("service-original-actors",ready)
                if len(w.rooms["Service"].walkboxes)==4:
                    # Walk from the painted upper landing down the actual
                    # diagonal staircase, then return to the deck. Check a
                    # visible intermediate foot anchor rather than infer
                    # physically grounded navigation from door arrival alone.
                    trace=start_trace();_walk_click(*at((120,141)));park()
                    wait("spieler-unteres-deck",lambda im:w.hero_matches(im,"Service",[(x,y) for x in range(117,124,3) for y in range(139,144,2)])>.55,25)
                    frames=stop_trace(trace)
                    seen=False
                    for index,(_,_,im) in enumerate(frames):
                        if w.hero_matches(im,"Service",[(x,y) for y in range(121,132,3) for x in range(92+(y-121),110+(y-121),4)])>.55:
                            trace_png(im,"spieler-auf-gemalter-treppe");seen=True;break
                    assert seen,"No visible grounded intermediate stair pose"
                    _walk_click(*at((66,111)));park()
                    wait("spieler-oberes-deck",lambda im:w.hero_matches(im,"Service",[(x,y) for x in range(63,70,3) for y in range(109,114,2)])>.55,25)
                    report["actual_visible_stair_traversal"]=True
                push("StatusPanel");hold("ack-before-alarm-denied",ready,3)
                baseline=audio_mark();time.sleep(1);alarm_start=audio_mark()
                trace=start_trace()
                sent=False;ack=False;motion=False;masked=set()
                try:
                    push("AlarmPanel")
                    deadline=time.monotonic()+15
                    while time.monotonic()<deadline:
                        if not trace[1]:time.sleep(.02);continue
                        _,_,im=trace[1][-1]
                        alarm=w.object_state(im,"AlarmPanel",0);ack=w.object_state(im,"StatusPanel",0)
                        if alarm and not sent:
                            ack_begin=audio_mark();push("StatusPanel");sent=True
                        if sent and ack and w.actor(im,"SpeakerTechnician",goal=264) and w.actor(im,"SpeakerRobot",goal=56):
                            capture("alarm-settled");break
                        time.sleep(.04)
                finally:frames=stop_trace(trace)
                alarm_end=audio_mark()
                for seconds,offset,im in frames:
                    if not w.object_state(im,"AlarmPanel",0):continue
                    tech=w.actor(im,"SpeakerTechnician");robot=w.actor(im,"SpeakerRobot")
                    alarm=w.object_state(im,"AlarmPanel",0);ack=w.object_state(im,"StatusPanel",0)
                    row={"seconds":round(seconds,3),"tech":tech,"robot":robot,"alarm":alarm,"ack":ack}
                    i=len(report["actor_trace"]);report["actor_trace"].append(row)
                    informative=False
                    for name,actor in (("tech",tech),("robot",robot)):
                        if actor and actor["concealed"]>10 and actor["paint_intact"]>.72:
                            masked.add(name);informative=True
                    if tech and robot and 42<tech["x"]<254 and 66<robot["x"]<278:
                        motion=True;informative=True
                    if informative:trace_png(im,f"alarm-motion-{i:03d}")
                assert sent and ack and motion and masked, "No actual simultaneous moving NPCs, painted masking or interactive acknowledgement"
                audio.cue("station-alarm","StationSiren",alarm_start,alarm_end)
                audio_file("alarm",alarm_start,alarm_end)
                report["native_independent_actors_and_foreground"]=sorted(masked)
                # The actual acknowledgement ran during the captured actor
                # motion; use its PCM interval even if the caption finished
                # while the offline visual frames were being analyzed.
                clear_text("ack-voice-finished","Service")
                audio.voice("Ada-acknowledgement",voice_ids["sequence:1:2"],ack_begin)
                speak("SpeakerTechnician",264,"Ada-greeting","room.service.object.technician.talk.0")
                speak("SpeakerRobot",56,"K4-greeting","room.service.object.robot.talk.0")
                pickup("Relay","Service")
                passage("Door2","Reactor","reactor");room_music("Reactor");pickup("Coolant","Reactor")
                walk("Door3");hold("airlock-no-power",repair,4)
                denied("Relay","DoorLocalRepairPower","relay-without-tool")
                denied("Coolant","CoolingPanel","coolant-before-power")
                passage("Back3","Service","service-return")
                assert w.object_state(capture("relay-origin-empty"),"Relay",0)
                passage("Back2","Control","control-return");pickup("Tool","Control")
                passage("Door","Service","service-with-tool")
                passage("Door2","Reactor","reactor-with-tool")
                denied("Coolant","DoorLocalRepairPower","wrong-item")
                hint_trace=start_trace() if revised else None
                begin=audio_mark();use("Relay","DoorLocalRepairPower","Reactor","repair-power");carried.remove("Relay")
                wait("power-restored",lambda im:repair(im,True))
                first_caption=show_text("Nika-power","Reactor")
                spoken("Nika-power","sequence:2:1","Reactor",begin,show=False)
                if revised:
                    hint=next(t for t in voice_targets((data/"project.json").read_text()) if "Setze das blaue Kuehlmodul in das Pult rechts" in t.text)
                    # Preserve a distinct visible second subtitle as well as its
                    # actual native voice. Use the longer caption's visible ink.
                    voc=audio.sounds[hint.sound_id]
                    time.sleep((len(voc)-33)/(1_000_000/(256-voc[30]))+1)
                    clear_text("Nika-naechster-schritt-beendet","Reactor")
                    frames=stop_trace(hint_trace)
                    first_ink=ink(first_caption,"Reactor")
                    candidates=[]
                    for _,_,frame in frames:
                        mask=ink(frame,"Reactor")
                        ys,xs=np.nonzero(mask)
                        if len(xs)>first_ink.sum()*1.25 and xs.min()>=5 and xs.max()<315 and ys.max()-ys.min()>=10:
                            candidates.append((len(xs),frame))
                    assert candidates,"Missing visible separate coolant instruction caption"
                    trace_png(max(candidates,key=lambda v:v[0])[1],"Nika-konkreter-naechster-schritt-caption")
                    audio.voice("Nika-konkreter-naechster-schritt",hint.sound_id,begin)
                    report["actual_power_followup_voice"]=hint.sound_id
                    report["actual_power_followup_caption"]=True
                walk("Door3");hold("airlock-no-cooling",lambda im:repair(im,True),4)
                begin=audio_mark();use("Coolant","CoolingPanel","Reactor","cooling");carried.remove("Coolant")
                wait("cooling-active",lambda im:repair(im,True,True))
                spoken("Nika-cooling","sequence:3:2","Reactor",begin)
                passage("Back3","Service","repaired-service-return")
                assert w.object_state(capture("repaired-relay-origin"),"Relay",0)
                passage("Door2","Reactor","repaired-reactor-return")
                assert repair(capture("repair-persisted"),True,True)
                passage("Door3","Airlock","airlock-ready");room_music("Airlock")
                wait("checkpoint-ready",lambda im:window(im,1) and w.object_state(im,"EvacuationPanel",1) and w.object_state(im,"LaunchPanel",1))
                report["native_ordered_repair_and_inventory"]=True
                # Actual native checkpoint, not a crafted state.
                stable=capture("save-ready");open_native_global_menu();time.sleep(2);capture("save-menu")
                verify_global_menu_ready(output/"scummvm-save-menu.png")
                verify_save_menu_open(output/"scummvm-save-ready.png",output/"scummvm-save-menu.png")
                _click(512,367);time.sleep(2);_click(298,285);time.sleep(2)
                subprocess.run(["xdotool","type","--clearmodifiers","--delay","60","Station 7 vor Zeitfenster"],check=True)
                _click(618,414);slot=saves/"tentacle.s01"
                wait("checkpoint-saved",lambda im:slot.is_file() and slot.stat().st_size>0 and window(im,1))
            report["checkpoint_sha256"]=sha256(slot.read_bytes()).hexdigest()
            if not skip:
                probe_pilot()

            if prior_window:
                # The exact same game's real first route already proved
                # expiry, retry, abandonment and hatch persistence. Use the
                # actual positive solution once from the same real save,
                # rather than replay the already proven variants.
                push("WindowPanel");wait("window-active",lambda im:window(im,2))
                started=time.monotonic();push("HatchPanel")
                wait("hatch-open-in-time",lambda im:window(im,1,True))
                assert time.monotonic()-started<12
                report["window_solution_from_proven_checkpoint"]=True
            else:
                for name in ("LaunchPanel","EvacuationPanel","HatchPanel"):
                    push(name)
                    hold(name+"-before-window-denied",lambda im:window(im,1) and w.object_state(im,"EvacuationPanel",1) and w.object_state(im,"LaunchPanel",1),3)
                push("WindowPanel");wait("window-active",lambda im:window(im,2))
                started=time.monotonic();time.sleep(4);push("WindowPanel")
                wait("window-expired",lambda im:window(im,0))
                elapsed=time.monotonic()-started;assert 10<=elapsed<=14.5,elapsed
                report["window_elapsed_seconds"]=round(elapsed,3)
                push("HatchPanel");hold("late-hatch-denied",lambda im:window(im,0),3)
                push("WindowPanel");wait("window-active-abandon",lambda im:window(im,2))
                passage("Back4","Reactor","abandoned-return")
                assert repair(capture("abandoned-repair"),True,True)
                passage("Door3","Airlock","window-reentry")
                wait("abandoned-window-expired",lambda im:window(im,0))
                push("WindowPanel");wait("window-retry-active",lambda im:window(im,2));started=time.monotonic()
                push("HatchPanel");wait("hatch-open-in-time",lambda im:window(im,1,True))
                assert time.monotonic()-started<12
                hold("hatch-open-beyond-duration",lambda im:window(im,1,True),14)
                push("WindowPanel");hold("timer-after-success-denied",lambda im:window(im,1,True),3)
                passage("Back4","Reactor","hatch-reactor-return");assert repair(capture("hatch-repair-intact"),True,True)
                passage("Door3","Airlock","hatch-persisted");wait("hatch-open-persisted",lambda im:window(im,1,True))
                report["native_window_expiry_retry_and_persistence"]=True
            push("LaunchPanel");hold("launch-before-evacuation-denied",lambda im:window(im,1,True) and w.object_state(im,"LaunchPanel",1) and w.object_state(im,"EvacuationPanel",1),4)
            # Capture actual Airlock bed before native cut, then the
            # separate signal and MIDI phase. The regular scene-pause setting
            # must leave no bed in MIDI and restore the exact original loop.
            room_music("Airlock",force=True);cut_start=audio_mark()
            trace=start_trace()
            gesture=None;escaped=False;moving=0;observations=report["evacuation_trace"];when=time.monotonic()
            try:
                push("EvacuationPanel")
                while time.monotonic()-when<65:
                    if not trace[1]:time.sleep(.02);continue
                    seconds,offset,im=trace[1][-1]
                    left=w.camera(im,"Airlock")
                    if left==312:
                        signal=w.actor(im,"SpeakerPilot",left,goal=496,signal_only=True)
                        if signal:
                            row={"seconds":round(seconds,3),"camera":472,"pilot":signal,"pcm":offset}
                            if gesture is None:gesture=row;capture("pilot-signal-in-rescue-bay")
                            elif skip and not escaped and row["seconds"]-gesture["seconds"]>=1.5:
                                subprocess.run(["xdotool","key","Escape"],check=True);escaped=True
                    if left==0 and w.object_state(im,"EvacuationPanel",0) and w.actor(im,"SpeakerPilot",goal=216):
                        finish={"seconds":round(seconds,3),"pcm":offset};capture("pilot-returned");break
                    time.sleep(.04)
                else:raise AssertionError("Native evacuation did not return to same camera/ready state")
            finally:frames=stop_trace(trace)
            for seconds,offset,frame in frames:
                left=w.camera(frame,"Airlock");actor=None
                if left is not None:
                    if 0<left<312:
                        actor=w.actor(frame,"SpeakerPilot",left)
                    elif left==312:
                        actor=w.actor(frame,"SpeakerPilot",left,goal=496)
                    else:
                        actor=w.actor(frame,"SpeakerPilot",goal=216) or w.actor(frame,"SpeakerPilot",goal=194)
                    if actor and 180<actor["x"]<440 and 0<left<300:
                        moving+=1;trace_png(frame,f"evacuation-motion-{moving:03d}")
                row={"seconds":round(seconds,3),"camera":None if left is None else left+160,"pilot":actor,"pcm":offset}
                observations.append(row)
            assert gesture and moving>=2 and escaped==skip, "Missing actual camera follow, signal gesture or active Escape"
            # Capture observed VOC and subsequent independent MIDI time spans.
            music_end=next((x for x in observations if x["seconds"]>=gesture["seconds"]+1.2),None)
            assert music_end
            audio_file("evacuation",cut_start,finish["pcm"])
            audio_file("evacuation-signal",cut_start,gesture["pcm"])
            audio_file("evacuation-midi",gesture["pcm"],music_end["pcm"])
            scene_checks=True
            try:audio.cue("evacuation-signal","EvacuationSignal",cut_start,gesture["pcm"],seconds=1.5,minimum=.67)
            except AssertionError as error:
                print("Independent scene signal check:",error,flush=True)
                scene_checks=False
            try:audio.midi_without_bed(gesture["pcm"],music_end["pcm"])
            except AssertionError as error:
                print("Independent scene MIDI check:",error,flush=True)
                scene_checks=False
            time.sleep(1);start=audio_mark();time.sleep(7)
            try:
                audio.room("Airlock",start)
                audio.evidence["airlock_bed_restored_after_"+("escape" if skip else "normal")]=True
            except AssertionError as error:
                print("Independent scene music restoration check:",error,flush=True)
                scene_checks=False
            report["scene_audio_passed"]=scene_checks
            assert window(im,1,True) and w.object_state(im,"LaunchPanel",1)
            report["final_signature"]={"camera_center":160,"pilot_x":216,"window_idle":True,"hatch_open":True,"evacuation_ready":True,"tool_preserved":True}
            push("EvacuationPanel");hold("evacuation-repeat-denied",lambda im:window(im,1,True) and w.object_state(im,"EvacuationPanel",0),3)
            passage("Back4","Reactor","evacuated-reactor-return");assert repair(capture("evacuated-repair-intact"),True,True)
            passage("Back3","Service","evacuated-service-return")
            im=capture("evacuated-alarm-intact")
            assert w.object_state(im,"AlarmPanel",0) and w.object_state(im,"StatusPanel",0)
            passage("Door2","Reactor","evacuated-reactor-again")
            passage("Door3","Airlock","evacuation-persisted")
            wait("evacuation-ready-and-hatch",lambda im:window(im,1,True) and w.object_state(im,"EvacuationPanel",0))
            baseline=capture("launch-before");caption_color=np.array((212,234,219))
            baseline_ink=w.close(baseline[:75],caption_color,4)
            ending_begin=audio_mark();push("LaunchPanel")
            deadline=time.monotonic()+45;seen=False
            while time.monotonic()<deadline and process.poll() is None:
                im=capture("launch-consequence")
                caption=w.close(im[:75],caption_color,4)&~baseline_ink
                ys,xs=np.nonzero(caption)
                if (w.in_room(im,"Airlock") and w.object_state(im,"LaunchPanel",0)
                    and len(xs)>=40 and int(xs.max())-int(xs.min())>=60):
                    report["ending_caption_pixels"]=len(xs)
                    report["ending_caption_shape"]=sorted([int(x-xs.min()),int(y-ys.min())] for x,y in zip(xs,ys))
                    seen=True;break
                time.sleep(.12)
            assert seen,"Native launch consequence not visible"
            assert process.wait(timeout=45)==0
            audio.voice("Liv-ending",voice_ids["sequence:8:2"],ending_begin)
            report["audio"]=audio.evidence
            assert sha256(slot.read_bytes()).hexdigest()==report["checkpoint_sha256"]
            report["passed"]=True
            report["overall_passed"]=bool(scene_checks and (skip or (report.get("pilot_caption_visible") and report.get("pilot_voice_match"))))
        except BaseException:
            if process.poll() is None:capture("failure")
            raise
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=8)
            report["audio"]=audio.evidence
            (output/"completed.json").write_text(json.dumps(report,indent=2))
    pcm.unlink(missing_ok=True)

if __name__=="__main__":
    archive,output=Path(sys.argv[1]),Path(sys.argv[2])
    if len(sys.argv)>3 and sys.argv[3] in ("both","resume"):
        before=None;checkpoint=None
        if sys.argv[3]=="resume":
            assert len(sys.argv)==6
            checkpoint=Path(sys.argv[4]);before=json.loads(Path(sys.argv[5]).read_text())
            assert sha256(checkpoint.read_bytes()).hexdigest()==before["checkpoint_sha256"]
            assert before["opening_notice_visible"] and before["native_ordered_repair_and_inventory"] and before["native_window_expiry_retry_and_persistence"]
            assert before["native_independent_actors_and_foreground"]==["robot","tech"]
            assert before["audio"]["control_beyond_48_second_source"]
            for room in ("Control","Service","Reactor","Airlock"):assert before["audio"]["room:"+room][room+"Originalmusik"]>.67
            for line in ("Ada-acknowledgement","Ada-greeting","K4-greeting","Nika-power","Nika-cooling"):assert "voice:"+line in before["audio"]
            play(archive,output/"normal",False,checkpoint,prior_window=True)
        else:
            assert len(sys.argv)==4,"Narrative replay must create its own actual native save"
            play(archive,output/"normal",False)
            checkpoint=output/"normal"/"saves"/"tentacle.s01"
        play(archive,output/"escape",True,checkpoint,prior_window=before is not None)
        first=json.loads((output/"normal"/"completed.json").read_text())
        second=json.loads((output/"escape"/"completed.json").read_text())
        assert first["passed"] and second["passed"]
        assert first["checkpoint_sha256"]==second["checkpoint_sha256"]
        assert first["final_signature"]==second["final_signature"]
        assert first["ending_caption_shape"]==second["ending_caption_shape"]
        opening=before["opening_notice_visible"] if before is not None else first["opening_notice_visible"]
        overall=bool(opening and first.get("pilot_caption_visible") and first.get("pilot_voice_match") and first.get("scene_audio_passed") and second.get("scene_audio_passed"))
        (output/"completed.json").write_text(json.dumps({"passed":overall,"previous_real_route":before,"normal":first,"escape":second},indent=2))
        assert overall,"Native route completed but an audio or readable-dialogue gate remains open"
    else:
        play(archive,output,False)

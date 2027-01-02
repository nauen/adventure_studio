"""Play all four normally authored Sternzeichen rooms and actual new puzzle in stock ScummVM."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,os,subprocess,sys,time,wave,threading
import numpy as np
from PIL import ImageGrab,Image
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_role_voices import voice_targets
from adventure_studio.studio_screen_overlay import ScreenOverlayStep
from adventure_studio.scumm_project import VoiceLineStep
from adventure_studio.scumm_dialogue_probe import _click,_walk_click
from adventure_studio.scumm_save_load_probe import open_native_global_menu,verify_global_menu_ready,verify_save_menu_open
from play_station_narrative import ArtWitness,LEFT,TOP,W,H
from play_lighthouse_chapter import recorded_voice
from professor_audio_witness import assert_source,RATE,FRAME

def play(archive,output,expected_costume="FennaLeuchtturm",gesture="KeyTalk",meridian_original_audio=False,chapter_continuation=False,staged_chapters=False,epilogue=False,restart_after_rescue=False,player_feedback=False):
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
    rooms={r.name:r for r in model.rooms};start,goal=rooms["Werkraum"],rooms["Kuppel"]
    meridian=rooms.get("MeridianChamber")
    ruth="SpeakerRuth" in w.actors
    if ruth:assert w.actors["SpeakerRuth"].costume=="RuthOriginal" and w.actors["SpeakerRuth"].talk_hotspot=="Ruth"
    expected_rooms={"Werkraum","Kuppel","ChartArchive","WeatherDeck"} | ({"MeridianChamber"} if meridian else set())
    if chapter_continuation:expected_rooms.update(("SignalRoom","RelayRoom"))
    if epilogue:expected_rooms.add("DawnArchive")
    assert model.rooms[0].name=="Werkraum" and set(rooms)==expected_rooms
    chart,deck=rooms["ChartArchive"],rooms["WeatherDeck"]
    assert chart.authored_background and deck.authored_background
    assert w.actors["SpeakerJonas"].costume=="JonasOriginal" and w.actors["SpeakerJonas"].talk_hotspot=="Jonas"
    assert start.authored_background and goal.authored_background and model.ego_costume=="MaraOriginal"
    assert w.actors["SpeakerFenna"].costume==expected_costume and w.actors["SpeakerFenna"].talk_hotspot=="Fenna"
    gesture_frames=set()
    if gesture:
        anim=next(a for a in w.costumes[expected_costume].animations if a.name==gesture)
        gesture_frames=set(next(d.commands for d in anim.directions if d.direction=="W"))
        assert len(gesture_frames)>1 and any(c.animation==gesture for c in model.dialogue_animation_cues)
    observed_gesture=set()
    targets=voice_targets(raw,include_feedback=bool(player_feedback));assert len(targets)>=6 and all(t.sound_id for t in targets)
    fenna=next(t for t in targets if "Nimm die Kurbel" in t.text or "Nimm" in t.text and "Kurbel" in t.text or "Kurbel, Mara" in t.text)
    key=next(h for h in start.hotspots if h.id=="ItemCrank")
    disc="ItemStarDisc"
    door=next(h for h in start.hotspots if h.exit_destination==goal.name)
    scope=next(rule.target_id for rule in goal.use_rules if rule.item_id==disc)
    sounds={a.id:a.voc for a in model.sound_assets};voc=sounds[fenna.sound_id]
    pcm=output/"audio.pcm";result={"passed":False}
    if staged_chapters:
        chapter_scenes={s.room:s for s in model.interaction_sequences if s.verb=="Use"
                        and any(isinstance(step,ScreenOverlayStep) for step in s.steps)}
        assert set(chapter_scenes)=={"Kuppel","SignalRoom"}
        chapter_shots={room:next(x for x in seq.steps if isinstance(x,ScreenOverlayStep)) for room,seq in chapter_scenes.items()}
        chapter_voices={room:next(x for x in seq.steps if isinstance(x,VoiceLineStep)) for room,seq in chapter_scenes.items()}
        assert all(x.is_fullscreen for x in chapter_shots.values()) and all(x.sound_id in sounds for x in chapter_voices.values())
    def shot_matches(im,room):
        shot=chapter_shots[room]
        expected=np.frombuffer(shot.rgba,np.uint8).reshape((200,320,4))[:,:,:3].astype(np.int16)
        score=float(w.close(im,expected,12).mean())
        if score>.88:
            result[room+"_original_shot_score"]=score
            return True
        return False
    def prove_chapter_voice(room,begin):
        audio=read(begin);retain(room+"-chapter-voice",audio)
        target=chapter_voices[room]
        assert recorded_voice(sounds[target.sound_id],audio),target.text
        result[room+"_chapter_voice"]=target.sound_id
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
    def cycle_mask(r):
        indices=np.frombuffer(r.pixels,np.uint8).reshape((r.geometry.room_height,r.geometry.room_width))
        return np.isin(indices,[i for c in r.palette_cycles for i in range(c.first,c.last+1)]) if player_feedback else np.zeros(indices.shape,bool)
    def world_offset(im,r):
        left=w.camera(im,r.name)
        if left is not None and not (player_feedback and r.palette_cycles):return left
        xx,yy=np.meshgrid(np.arange(5,316,9),[40,48,56,64,104,112,120,128])
        xx=xx.ravel();yy=yy.ravel();world=w.back[r.name]
        offsets=np.arange(world.shape[1]-320+1)
        valid=~cycle_mask(r)[yy[None,:],xx[None,:]+offsets[:,None]]
        scores=(w.close(world[yy[None,:],xx[None,:]+offsets[:,None]],im[yy,xx][None,:])&valid).sum(axis=1)/np.maximum(valid.sum(axis=1),1)
        best=int(np.argmax(scores))
        return int(offsets[best]) if scores[best]>=.76 else None
    def caption(im,r,left,color,exclude=None):
        if left is None:return (0,None)
        upper=im[:72];m=w.close(upper,np.array(color),10)&~w.close(upper,w.back[r.name][:72,left:left+320],18)
        m[:10]=False
        m &= ~cycle_mask(r)[:72,left:left+320]
        if exclude is not None:
            _,obj=w.objects[exclude]
            palette=np.array(r.palette,dtype=np.int16)
            a=palette[np.frombuffer(obj.image_state(1).pixels,np.uint8).reshape(obj.height,obj.width)]
            b=palette[np.frombuffer(obj.image_state(2).pixels,np.uint8).reshape(obj.height,obj.width)]
            mask=np.any(a!=b,axis=2)
            x=obj.x-left;y=obj.y;h=min(obj.height,72-y);cl=max(0,-x);cr=min(obj.width,320-x)
            if h>0 and cr>cl: m[y:y+h,x+cl:x+cr]&=~mask[:h,cl:cr]
        ys,xs=np.nonzero(m)
        if not len(xs):return (0,None)
        return len(xs),(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
    def seek_world(x,r=start):
        for i in range(6):
            im=grab("walk-observatory");left=world_offset(im,r)
            assert left is not None
            if left+16<=x<left+304:return im,left
            _walk_click(*at((307 if x>=left+304 else 12,132)));time.sleep(3)
        raise AssertionError(f"Object at world x{x} never enters viewport")
    def expected_paint(r,left):
        world=w.back[r.name][:,left:left+320].copy()
        states=[]
        if r.name=="Werkraum":
            # Room re-entry must retain the actually opened painted door.
            states=[("DoorRouteArchiveRoute",1)]
            if result.get("door_open_visible"):states.append((door.id,2))
        if r.name=="ChartArchive" and result.get("meridian_door_open"):
            states.append(("DoorRouteMeridianRoute",2))
        if epilogue and r.name=="RelayRoom":
            states.append(("DoorRouteVermaechtnisEntrance",2 if result.get("epilogue_gate_open") else 1))
        for identity,state in states:
            _,h=w.objects[identity]
            lo=max(h.x,left);hi=min(h.x+h.width,left+320)
            if hi>lo:
                idx=np.frombuffer(h.image_state(state).pixels,np.uint8).reshape(h.height,h.width)
                painted=np.asarray(r.palette,dtype=np.int16)[idx]
                region=world[h.y:h.y+h.height,lo-left:hi-left]
                if h.object_background_key is not None:
                    tile=idx[:,lo-h.x:hi-h.x]
                    region[:]=np.where((tile==h.object_background_key)[...,None],region,painted[:,lo-h.x:hi-h.x])
                else:
                    region[:]=painted[:,lo-h.x:hi-h.x]
        return world
    def strip_ready(im,r,left,off):
        static=~cycle_mask(r)[38:65:3,left+off:left+off+8:2]
        matched=w.close(im[38:65:3,off:off+8:2],expected_paint(r,left)[38:65:3,off:off+8:2])
        return not static.any() or matched[static].mean()>.65
    def art_ready(im,r):
        left=world_offset(im,r)
        if left is None:return False
        # The native pixel-dissolve can already satisfy camera matching
        # before filling the final strips or redrawing the action bar.
        # Wait for the same complete art predicate used by the witness.
        return (all(strip_ready(im,r,left,off)
                    for off in range(0,320,8)) and
                np.count_nonzero(w.close(im[156:200,:150],np.array((243,219,183)),8))>60)
    def check_art(im,r):
        left=world_offset(im,r);assert left is not None
        for off in range(0,320,8):
            assert strip_ready(im,r,left,off),(r.name,off)
    def witness_cycle(r,label):
        park();time.sleep(2)
        base=grab(label+"-phase-a");left=world_offset(base,r);assert left is not None
        mask=cycle_mask(r)[:,left:left+320];assert np.count_nonzero(mask)>100
        best=0
        for i in range(14):
            time.sleep(.19);frame=grab(label+"-phase-b")
            assert world_offset(frame,r)==left
            changed=int(np.count_nonzero((~w.close(frame[:r.geometry.room_height],base[:r.geometry.room_height],4))&mask))
            best=max(best,changed)
            if best>100:break
        assert best>100,(r.name,label,best)
        result[label+"_painted_pixels_changed"]=best
    def feedback_hint(r,label,fragment,begin,obj=None,state=None):
        target=next(t for t in targets if fragment in t.text)
        def shown(im):
            left=world_offset(im,r)
            if left is None or (state is not None and not w.object_state(im,obj,state,left)):return False
            n,box=caption(im,r,left,(197,179,148),obj if state is not None else None)
            return n>80 and box and 2<box[0]<=box[2]<318
        wait(label,shown,30)
        time.sleep(8)
        audio=read(begin);retain(label+"-voice",audio)
        assert recorded_voice(sounds[target.sound_id],audio),target.text
        result[label+"_voice"]=target.sound_id
        return grab(label+"-settled")
    def room_music(name,seconds=6,others=()):
        a=mark();time.sleep(seconds);audio=read(a);retain(name+"-actual",audio)
        return assert_source(audio,(name,sounds[name]),tuple((other,sounds[other]) for other in others))
    def transition(r,dest,label,trace=False,trace_actor="SpeakerJonas"):
        name=trace_actor.removeprefix("Speaker").lower()
        h=next(h for h in r.hotspots if h.exit_destination==dest.name)
        im,left=seek_world(h.x+h.width//2,r)
        frames=[];stop=threading.Event()
        if trace:
            def sample():
                while not stop.is_set():
                    im=ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                    frames.append(np.asarray(im.convert("RGB"),np.int16)[TOP:TOP+2*H:2,LEFT:LEFT+2*W:2].copy())
                    stop.wait(.015)
            thread=threading.Thread(target=sample,daemon=True);thread.start()
        if model.classic_presentation and h.label==model.classic_presentation.return_label:
            subprocess.run(["xdotool","mousemove","--sync",*map(str,at((h.x+h.width//2-left,h.y+h.height//2)))],check=True)
            time.sleep(.5);grab("localized-return-"+r.name)
        _walk_click(*at((h.x+h.width//2-left,h.y+h.height//2)));time.sleep(.4);park()
        arrived=wait(label,lambda im:art_ready(im,dest),40)
        if trace:
            time.sleep(2);stop.set();thread.join(timeout=5)
            assert not thread.is_alive()
            seen={};positions=set();unique=set();trace_images=[]
            # Inspect each independently captured distinct frame, not every
            # fourth sample: the short native walk had already reached the
            # second position before that sparse sampling could see its poses.
            for im in frames:
                if world_offset(im,dest) is None:continue
                crop=im[82:136,185:315]
                digest=sha256(crop.tobytes()).digest()
                if digest in unique:continue
                unique.add(digest)
                delta=~w.close(crop,w.back[dest.name][82:136,185:315],18)
                _ys,xs=np.nonzero(delta)
                if len(xs)<40:continue
                trace_images.append(Image.fromarray(crop.astype(np.uint8)).resize((260,108),Image.Resampling.NEAREST))
                center=int(np.median(xs))+185
                pose=w.actor(im,trace_actor,goal=center)
                if not pose:continue
                positions.add(pose["x"])
                if pose["frame"] not in seen:
                    seen[pose["frame"]]=pose["score"]
                    Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/f"scummvm-{name}-walk-{len(seen)}.png")
            if trace_images:
                sheet=Image.new("RGB",(260*min(len(trace_images),8),108*((len(trace_images)+7)//8)))
                for i,tile in enumerate(trace_images):sheet.paste(tile,((i%8)*260,(i//8)*108))
                sheet.save(output/f"scummvm-{name}-walk-trace.png")
            result[f"{name}_native_walk"]={"frames":seen,"positions":sorted(positions),"samples":len(frames),"distinct":len(unique)}
            print(f"Actual {name} walk capture:",result[f"{name}_native_walk"],flush=True)
            assert len(positions)>=3 and len([n for n in seen if "Contact" in n or "Passing" in n])>=2,(positions,seen)
        return arrived
    def talk_j(complete):
        pos=208
        before=wait("jonas-standing",lambda im:world_offset(im,chart)==0 and w.actor(im,"SpeakerJonas",goal=pos))
        assert w.slot(before,"ItemCalibration") is None
        rule=next(rule for rule in chart.talk_rules if rule.speaker_id=="Jonas")
        choices=tuple(rule.choices)+tuple(c for stage in rule.stages for c in stage.choices)
        hint=next(c for c in choices if "Windmessung" in c.caption)
        correction=next(c for c in choices if "Messstreifen" in c.caption)
        begin=mark()
        click((55,188));click((pos,114));park()
        def answer_visible(im,c):
            return world_offset(im,chart)==0 and w.object_state(im,c.object_id,1)
        menu=wait("jonas-antworten-mit-messung" if complete else "jonas-antworten-ohne-messung",
                  lambda im:answer_visible(im,hint) and answer_visible(im,correction)==complete,35)
        assert answer_visible(menu,correction)==complete
        selected=correction if complete else hint
        _walk_click(*at(w.target(selected.object_id)));park()
        seen_signal=False;owned=False;captions=[];end=time.monotonic()+14
        while time.monotonic()<end:
            assert process.poll() is None
            im=grab("jonas-korrektur" if complete else "jonas-hinweis")
            own=w.slot(im,"ItemCalibration") is not None
            owned|=own
            left=world_offset(im,chart)
            if left is not None:
                for color in ((243,219,183),(255,226,166),(197,179,148)):
                    count,bounds=caption(im,chart,left,color)
                    if count>80 and bounds and 2<bounds[0]<=bounds[2]<318:captions.append(count)
                if complete and not seen_signal and w.actor(im,"SpeakerJonas",goal=pos,signal_only=True):
                    seen_signal=True
                    Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-jonas-signal.png")
            time.sleep(.15)
        audio=read(begin);retain("jonas-korrektur-voice" if complete else "jonas-hinweis-voice",audio)
        matching=[t for t in targets if ("Der Sturm hat" in t.text or
                selected.caption==t.text or any(t.text==line for line in selected.reply_lines))]
        assert len(matching)>=2,[(t.id,t.text) for t in matching]
        for target in matching:
            assert recorded_voice(sounds[target.sound_id],audio),target.text
        assert owned==complete and captions and (not complete or seen_signal),(owned,seen_signal,captions)
        result["jonas-correction" if complete else "jonas-hint"]={"gift":owned,"signal":seen_signal,"voice_ids":[t.sound_id for t in matching],"caption_pixels":max(captions)}
    def talk_r(complete):
        pos=208
        before=wait("ruth-standing",lambda im:world_offset(im,meridian)==0 and w.actor(im,"SpeakerRuth",goal=pos))
        assert w.slot(before,"ItemPolarisLens") is None
        rule=next(rule for rule in meridian.talk_rules if rule.speaker_id=="Ruth")
        choices=tuple(rule.choices)+tuple(c for stage in rule.stages for c in stage.choices)
        hint=next(c for c in choices if "Wozu dient" in c.caption)
        correction=next(c for c in choices if "Korrekturblatt" in c.caption)
        begin=mark()
        click((55,188));click((pos,114));park()
        def answer_visible(im,c):
            return world_offset(im,meridian)==0 and w.object_state(im,c.object_id,1)
        menu=wait("ruth-antworten-mit-messung" if complete else "ruth-antworten-ohne-messung",
                  lambda im:answer_visible(im,hint) and answer_visible(im,correction),35)
        assert answer_visible(menu,correction)
        selected=correction if complete else hint
        _walk_click(*at(w.target(selected.object_id)));park()
        seen_signal=False;owned=False;captions=[];end=time.monotonic()+14
        while time.monotonic()<end:
            assert process.poll() is None
            im=grab("ruth-korrektur" if complete else "ruth-hinweis")
            own=w.slot(im,"ItemPolarisLens") is not None
            owned|=own
            left=world_offset(im,meridian)
            if left is not None:
                for color in ((243,219,183),(255,226,166),(197,179,148)):
                    count,bounds=caption(im,meridian,left,color)
                    if count>80 and bounds and 2<bounds[0]<=bounds[2]<318:captions.append(count)
                if complete and not seen_signal and w.actor(im,"SpeakerRuth",goal=pos,signal_only=True):
                    seen_signal=True
                    Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-ruth-signal.png")
            time.sleep(.15)
        audio=read(begin);retain("ruth-korrektur-voice" if complete else "ruth-hinweis-voice",audio)
        matching=[t for t in targets if ("Vaters Okular ist hier" in t.text or
                selected.caption==t.text or any(t.text==line for line in selected.reply_lines))]
        assert len(matching)>=2,[(t.id,t.text) for t in matching]
        for target in matching:
            assert recorded_voice(sounds[target.sound_id],audio),target.text
        assert owned==complete and captions and (not complete or seen_signal),(owned,seen_signal,captions)
        result["ruth-actual-handover" if complete else "ruth-hint-no-gift"]={"gift":owned,"signal":seen_signal,"voice_ids":[t.sound_id for t in matching],"caption_pixels":max(captions)}
    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())}
    saves=output/"saves";saves.mkdir()
    args=["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2",
          "--config="+str(output.resolve()/"scummvm.ini"),"--savepath="+str(saves.resolve()),
          "--path="+str(data.resolve())]
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen([*args,"tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            first=wait("werkraum-original",lambda im:art_ready(im,start),40)
            check_art(first,start);assert w.actor(first,"SpeakerFenna",left=world_offset(first,start),goal=208)
            assert w.slot(first,key.id) is None
            assert w.close(first[151:198,270:315],np.array((32,42,51)),5).mean()>.90
            # The wide painted room has a physical locked passage, not a room
            # entry that automatically ends the adventure.
            center=door.x+door.width//2
            im,left=seek_world(center);assert w.object_state(im,door.id,1,left)
            _walk_click(*at((center-left,door.y+door.height//2)));time.sleep(4);park()
            im=grab("kuppeltuer-locked")
            assert world_offset(im,start) is not None and w.slot(im,key.id) is None
            result["locked_before_gift"]=True
            time.sleep((len(sounds["WerkraumScore"])-33)/11025+1)
            result["workroom_music_after_loop"]=room_music("WerkraumScore")
            before,left=seek_world(208)
            assert w.actor(before,"SpeakerFenna",left=left,goal=208)
            click((55,188))
            xy=at((208-left,116));subprocess.run(["xdotool","mousemove","--sync",str(xy[0]),str(xy[1])],check=True)
            time.sleep(.65);grab("fenna-hover");begin=mark()
            # Capture the fast, once-only named animation independently of
            # slow camera/actor analysis and PNG compression. Earlier
            # witness observed the final key2 pose but missed the short
            # transitions at dialogue onset.
            gesture_trace=[];gesture_stop=threading.Event();gesture_errors=[]
            if gesture:
                def trace():
                    try:
                        while not gesture_stop.is_set():
                            frame=ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
                            pixels=np.asarray(frame.convert("RGB"),np.int16)[TOP:TOP+2*H:2,LEFT:LEFT+2*W:2].copy()
                            gesture_trace.append((time.monotonic(),pixels))
                            gesture_stop.wait(.025)
                    except BaseException as exc:gesture_errors.append(exc)
                gesture_thread=threading.Thread(target=trace,daemon=True);gesture_thread.start()
            subprocess.run(["xdotool","click","1"],check=True);time.sleep(.4);park()
            best=0;box=None;owned=False;until=time.monotonic()+15
            while time.monotonic()<until:
                im=grab("fenna-speech-sample");left=world_offset(im,start)
                matches=[caption(im,start,left,c) for c in ((243,219,183),(255,226,166))]
                count,bounds=max(matches,key=lambda v:v[0])
                if count>best:
                    best,box=count,bounds
                    Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-fenna-dialogue.png")
                if w.slot(im,key.id) is not None:owned=True
                time.sleep(.16)
            audio=read(begin);retain("fenna-voice",audio)
            if gesture:
                gesture_stop.set();gesture_thread.join(timeout=5)
                assert not gesture_thread.is_alive() and not gesture_errors,gesture_errors
                # Evaluate the real high-frequency native trace after the
                # dialogue so no analysis can cause missing animation frames.
                print("Independent native gesture samples:",len(gesture_trace),flush=True)
                seen_pixels=set()
                for sec,frame in gesture_trace:
                    left=world_offset(frame,start)
                    if left is None:continue
                    x=208-left
                    if not 22<=x<298:continue
                    digest=sha256(frame[80:135,x-22:x+23].tobytes()).digest()
                    if digest in seen_pixels:continue
                    seen_pixels.add(digest)
                    pose=w.actor(frame,"SpeakerFenna",left=left,goal=208)
                    if pose and pose["frame"] in gesture_frames and pose["frame"] not in observed_gesture:
                        observed_gesture.add(pose["frame"])
                        Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/f"scummvm-fenna-gesture-{len(observed_gesture):02d}.png")
                        print("Captured named gesture pose",pose["frame"],pose["score"],flush=True)
                result["actual_named_gesture_frames"]=sorted(observed_gesture)
            assert recorded_voice(voc,audio) and owned and best>120 and box[0]>2 and box[2]<318,(owned,best,box)
            if gesture:
                assert len(observed_gesture)>=2,("named gesture not visible",observed_gesture)
            result.update({"voice_source_matched":True,"caption_pixels":best,"caption_box":box,"gift_after_visible_dialogue":True})
            im,left=seek_world(center);assert w.slot(im,key.id) is not None
            click((108,160));click(w.slot(im,key.id))
            if model.classic_presentation:
                subprocess.run(["xdotool","mousemove","--sync",*map(str,at((center-left,door.y+door.height//2)))],check=True)
                time.sleep(.5);grab("localized-use-sentence")
            click((center-left,door.y+door.height//2));park()
            # Record the actual open artwork before walking through, or while
            # the native authored transition automatically takes place.
            opened=None;arrived=None;deadline=time.monotonic()+18
            while time.monotonic()<deadline and process.poll() is None:
                im=grab("kuppeltuer-state");left=world_offset(im,start)
                if left is not None and w.object_state(im,door.id,2,left):
                    opened=im
                    Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-kuppeltuer-open.png")
                    break
                if world_offset(im,goal) is not None:arrived=im;break
                time.sleep(.16)
            if player_feedback and opened is not None:
                time.sleep(5)
                now=grab("kuppeltuer-nach-sprachausgabe")
                if world_offset(now,goal) is not None:arrived=now
            if arrived is None:
                assert opened is not None,"Painted open passage was not visible"
                left=world_offset(opened,start);_walk_click(*at((center-left,door.y+door.height//2)))
                arrived=wait("sternkuppel-arrival",lambda im:art_ready(im,goal),40)
            result["door_open_visible"]=opened is not None
            if not art_ready(arrived,goal):arrived=wait("sternkuppel-settled",lambda im:art_ready(im,goal),40)
            check_art(arrived,goal);assert w.slot(arrived,disc) is None and w.object_state(arrived,disc,1)
            assert w.object_state(arrived,scope,1) and process.poll() is None
            result["dome_music"]=room_music("KuppelScore")
            if chapter_continuation:
                gate="DoorRouteTallichtEntrance"
                assert w.slot(arrived,"TallichtEvidence") is None and w.object_state(arrived,gate,1)
                begin=mark();_walk_click(*at(w.target(gate)));park()
                if player_feedback:denied=feedback_hint(goal,"zweites-kapitel-noch-gesperrt","Die Luke hat eine Kurbelaufnahme",begin,gate,1)
                else:
                    time.sleep(3);denied=grab("zweites-kapitel-noch-gesperrt")
                assert process.poll() is None and world_offset(denied,goal)==0 and w.object_state(denied,gate,1)
                result["chapter_locked_before_first_goal"]=True
            click((68,160));click(w.target(disc));park()
            owned=wait("sternscheibe-inventory",lambda im:world_offset(im,goal) is not None and w.slot(im,disc) is not None,20)
            # The original disc is deliberately insufficient until the
            # authored investigation across both new rooms is completed.
            click((108,160));click(w.slot(owned,disc));click(w.target(scope));park()
            time.sleep(4)
            denied=grab("teleskop-ohne-korrektur")
            assert process.poll() is None and world_offset(denied,goal)==0 and w.object_state(denied,scope,1) and w.slot(denied,"ItemCalibration") is None
            result["final_puzzle_requires_both"]=True
            transition(goal,start,"zurueck-zur-werkstatt")
            transition(start,chart,"kartenarchiv-original",trace=True)
            result["archive_music"]=room_music("ChartArchiveScore")
            talk_j(False)
            transition(chart,deck,"wettersteg-original")
            rain_started=time.monotonic()
            if player_feedback:
                seek_world(150,deck);witness_cycle(deck,"wettersteg-links-animation")
                seek_world(490,deck);witness_cycle(deck,"wettersteg-rechts-animation")
            meter="DoorLocalReadWeather"
            im,left=seek_world(520,deck);assert w.object_state(im,meter,1,left)
            click((108,160));click(w.slot(im,key.id));click(w.target(meter,left));park()
            def measured(im):
                l=world_offset(im,deck)
                return l is not None and w.object_state(im,meter,2,l) and w.slot(im,"ItemWeatherStrip") is not None
            measured_im=wait("messstreifen-und-registriergeraet",measured,30)
            result["weather_measurement_visible"]=True
            # Actual repeated ambience is sampled after the original PCM
            # source duration, not merely while its first playback persists.
            time.sleep(max(0,(len(sounds["WeatherDeckStorm"])-33)/22050+3-(time.monotonic()-rain_started)))
            result["outdoor_storm_after_loop"]=room_music("WeatherDeckStorm",others=("WerkraumScore","KuppelScore","ChartArchiveScore"))
            transition(deck,chart,"wettersteg-zurueck")
            talk_j(True)
            if meridian:
                # The new authored optical clue must be necessary, not a decorative side room.
                transition(chart,start,"kartenarchiv-mit-korrektur")
                transition(start,goal,"kuppel-noch-ohne-okular")
                im=grab("zwei-hinweise-ohne-okular")
                assert w.slot(im,disc) and w.slot(im,"ItemCalibration") and w.slot(im,"ItemPolarisLens") is None
                click((108,160));click(w.slot(im,disc));click(w.target(scope));park();time.sleep(3)
                denied=grab("teleskop-ohne-okular")
                assert process.poll() is None and world_offset(denied,goal)==0 and w.object_state(denied,scope,1)
                result["actual_lens_required"]=True
                transition(goal,start,"erneut-zurueck-zur-werkstatt")
                transition(start,chart,"erneut-ins-kartenarchiv")
                h=next(h for h in chart.hotspots if h.id=="DoorRouteMeridianRoute")
                im,left=seek_world(h.x+h.width//2,chart);assert w.object_state(im,h.id,1,left)
                click((108,160));click(w.slot(im,key.id));click(w.target(h.id,left));park()
                arrived=None;opened=None;deadline=time.monotonic()+20
                while time.monotonic()<deadline and process.poll() is None:
                    im=grab("meridianschrank-oeffnet");left=world_offset(im,chart)
                    if left is not None and w.object_state(im,h.id,2,left):
                        opened=im
                        Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-meridianschrank-offen.png")
                        break
                    if world_offset(im,meridian) is not None:arrived=im;break
                    time.sleep(.16)
                if arrived is None:
                    assert opened is not None,"Opened painted staircase not visible"
                    left=world_offset(opened,chart)
                    if ruth:
                        arrived=transition(chart,meridian,"meridiankammer-original",trace=True,trace_actor="SpeakerRuth")
                    else:
                        _walk_click(*at((h.x+h.width//2-left,h.y+h.height//2)))
                        arrived=wait("meridiankammer-original",lambda im:art_ready(im,meridian),40)
                result["meridian_door_open"]=True
                if not art_ready(arrived,meridian):arrived=wait("meridiankammer-settled",lambda im:art_ready(im,meridian),40)
                check_art(arrived,meridian)
                assert w.slot(arrived,"ItemPolarisLens") is None
                if meridian_original_audio:
                    assert sounds["MeridianChamberScore"][30]==206  # exact 20 kHz VOC
                    time.sleep((len(sounds["MeridianChamberScore"])-33)/20000+1)
                    result["meridian_music_after_loop"]=room_music("MeridianChamberScore",others=("ChartArchiveScore","WerkraumScore","KuppelScore","WeatherDeckStorm"))
                else:
                    result["meridian_music"]=room_music("MeridianChamberScore")
                obj=next(h for h in meridian.hotspots if h.id=="ItemPolarisLens")
                if ruth:
                    assert result.get("ruth_native_walk"),"Native Ruth entrance must be witnessed"
                    talk_r(False);talk_r(True)
                else:
                    im,left=seek_world(obj.x+obj.width//2,meridian)
                    assert w.object_state(im,obj.id,1,left)
                    click((68,160));click(w.target(obj.id,left));park()
                owned_lens=wait("polaris-okular-inventar",lambda im:world_offset(im,meridian) is not None and w.slot(im,obj.id) is not None,25)
                result["actual_lens_pickup"]=True
                im=transition(meridian,chart,"meridianschrank-zurueck")
                assert w.object_state(im,h.id,2,world_offset(im,chart)) and w.slot(im,obj.id) is not None
                if meridian_original_audio:
                    result["archive_music_after_meridian"]=room_music("ChartArchiveScore",others=("MeridianChamberScore",))
                result["opened_staircase_return"]=True
            transition(chart,start,"kartenarchiv-zurueck")
            transition(start,goal,"kuppel-erneuter-weg")
            im=grab("beide-hinweise-im-inventar")
            assert w.slot(im,disc) and w.slot(im,"ItemCalibration") and w.slot(im,"ItemWeatherStrip")
            if meridian:assert w.slot(im,"ItemPolarisLens") is not None
            chapter_voice_start=mark()
            click((108,160));click(w.slot(im,disc));click(w.target(scope));park()
            color=(197,179,148)
            def complete(im):
                left=world_offset(im,goal)
                if left is None or not w.object_state(im,scope,2,left):return False
                count,box=caption(im,goal,left,color,scope)
                if count>90 and box and 2<box[0]<=box[2]<318:
                    result["final_caption_pixels"]=int(count);return True
                return False
            wait("komet-und-abschluss",complete,30)
            if chapter_continuation:
                evidence="TallichtEvidence";gate="DoorRouteTallichtEntrance";fuse="ItemRelayFuse";radio="DoorLocalTallichtGoal"
                signal,relay=rooms["SignalRoom"],rooms["RelayRoom"]
                assert signal.authored_background and relay.authored_background
                first=wait("komet-sternplatte-und-neue-handlung",lambda im:world_offset(im,goal)==0 and w.slot(im,evidence) is not None,35)
                assert process.poll() is None and w.object_state(first,scope,2) and w.object_state(first,gate,1)
                result["first_chapter_completed_in_game"]=True
                if staged_chapters:
                    wait("kinoszene-notsignal",lambda im:shot_matches(im,"Kuppel"),25)
                    first=wait("kuppel-nach-kinoszene",lambda im:world_offset(im,goal)==0 and w.slot(im,evidence) is not None,25)
                    # Wait for the newly staged spoken reaction to finish before the next player action.
                    time.sleep(15 if player_feedback else 8);prove_chapter_voice("Kuppel",chapter_voice_start)
                    if player_feedback:
                        hint=next(t for t in targets if 'Mit der Kurbel oeffne ich' in t.text)
                        assert recorded_voice(sounds[hint.sound_id],read(chapter_voice_start)),hint.text
                    first=grab("kapitelregie-inventar-erhalten")
                    assert w.slot(first,evidence) is not None and w.object_state(first,scope,2)
                if player_feedback:
                    begin=mark();click((108,160));click(w.slot(first,evidence));click(w.target(gate));park()
                    first=feedback_hint(goal,'sternplatte-ist-kein-tuerwerkzeug','Die Luke hat eine Kurbelaufnahme',begin,gate,1)
                click((108,160));click(w.slot(first,key.id if player_feedback else evidence));click(w.target(gate));park()
                opened=wait("funkluke-offen",lambda im:world_offset(im,goal)==0 and w.object_state(im,gate,2),25)
                assert opened is not None
                result["reward_unlocks_second_chapter"]=True
                if player_feedback:time.sleep(6)
                second=transition(goal,signal,"zweites-kapitel-funkzentrale")
                check_art(second,signal)
                if player_feedback:witness_cycle(signal,"funkfenster-animation")
                assert w.slot(second,evidence) and w.slot(second,disc) and w.slot(second,"ItemPolarisLens") and w.object_state(second,radio,1)
                result["inventory_preserved_between_chapters"]=True
                result["signal_room_audio"]=room_music("SignalRoomScore",others=("WeatherDeckStorm",))
                begin=mark();click((108,160));click(w.slot(second,evidence));click(w.target(radio));park()
                if player_feedback:denied=feedback_hint(signal,"funkgeraet-ohne-sicherung","Ohne Sicherung kein Funk",begin,radio,1)
                else:
                    time.sleep(3);denied=grab("funkgeraet-ohne-sicherung")
                assert process.poll() is None and world_offset(denied,signal)==0 and w.object_state(denied,radio,1) and w.slot(denied,fuse) is None
                result["radio_requires_fuse"]=True
                machinery=transition(signal,relay,"maschinenraum-original");check_art(machinery,relay)
                result["relay_room_audio"]=room_music("RelayRoomScore",others=("SignalRoomScore",))
                if epilogue:
                    third_gate="DoorRouteVermaechtnisEntrance";third_key="VermaechtnisEvidence";third_goal="DoorLocalVermaechtnisGoal"
                    gate_obj=next(h for h in relay.hotspots if h.id==third_gate)
                    im,left=seek_world(gate_obj.x+gate_obj.width//2,relay)
                    assert w.object_state(im,third_gate,1,left) and w.slot(im,third_key) is None
                    begin=mark();_walk_click(*at(w.target(third_gate,left)));park()
                    if player_feedback:blocked=feedback_hint(relay,"morgenarchiv-vor-rettung-verschlossen","Hier passt keine Kurbel",begin,third_gate,1)
                    else:
                        time.sleep(3);blocked=grab("morgenarchiv-vor-rettung-verschlossen")
                    left=world_offset(blocked,relay)
                    assert left is not None and w.object_state(blocked,third_gate,1,left) and process.poll() is None
                    result["epilogue_locked_before_rescue"]=True
                    if player_feedback:
                        begin=mark();click((108,160));click(w.slot(blocked,key.id));click(w.target(third_gate,left));park()
                        feedback_hint(relay,"archivgang-falsches-werkzeug","Hier passt keine Kurbel",begin,third_gate,1)
                fuse_obj=next(h for h in relay.hotspots if h.id==fuse)
                im,left=seek_world(fuse_obj.x+fuse_obj.width//2,relay)
                assert w.object_state(im,fuse,1,left)
                begin=mark();click((68,160));click(w.target(fuse,left));park()
                if player_feedback:feedback_hint(relay,"sicherung-hinweis","Das ist die Ersatzsicherung",begin)
                owned=wait("sicherung-aufgenommen",lambda im:world_offset(im,relay) is not None and w.slot(im,fuse) is not None,25)
                assert w.slot(owned,evidence)
                back=transition(relay,signal,"funkzentrale-mit-sicherung")
                result["relay_return_with_fuse"]=True
                assert w.slot(back,evidence) and w.slot(back,fuse)
                if player_feedback:
                    begin=mark();click((108,160));click(w.slot(back,evidence));click(w.target(radio));park()
                    back=feedback_hint(signal,"sternplatte-ersetzt-keine-sicherung","Ohne Sicherung kein Funk",begin,radio,1)
                    assert w.slot(back,fuse) is not None
                second_voice_start=mark()
                click((108,160));click(w.slot(back,fuse if player_feedback else evidence));click(w.target(radio));park()
                def second_complete(im):
                    left=world_offset(im,signal)
                    if left is None or not w.object_state(im,radio,2,left):return False
                    count,box=caption(im,signal,left,color,radio)
                    if count>80 and box and 2<box[0]<=box[2]<318:
                        result["second_ending_caption_pixels"]=int(count);return True
                    return False
                wait("rettungsfunk-und-abschluss",second_complete,35)
                result["second_chapter_completed_in_game"]=True
                if staged_chapters:
                    wait("kinoszene-rettung",lambda im:shot_matches(im,"SignalRoom"),30)
                    prove_chapter_voice("SignalRoom",second_voice_start)
                if epilogue:
                    dawn=rooms["DawnArchive"]
                    # The prior real voiced rescue and original full-screen shot
                    # must not end the game. The new key leads onward.
                    second=wait("rettung-archivschluessel-erhalten",lambda im:world_offset(im,signal)==0 and w.slot(im,third_key) is not None,35)
                    assert process.poll() is None and w.slot(second,evidence)
                    assert (w.slot(second,fuse) is None)==bool(player_feedback)
                    time.sleep(8)
                    hint=next(t for t in targets if "Archivgang ist hinter" in t.text)
                    audio=read(second_voice_start);retain("archivhinweis-actual",audio)
                    assert recorded_voice(sounds[hint.sound_id],audio),hint.text
                    result["retained_rescue_and_new_archive_key"]=True
                    result["epilogue_hint_voice"]=hint.sound_id
                    if restart_after_rescue:
                        # Save via the actual native GMM, fully stop the original
                        # session, then launch the exact same export at slot 1.
                        # No generated state, project edit or test-game shortcut.
                        park();time.sleep(3)
                        before=wait("spieler-vor-speichern",lambda im:art_ready(im,signal) and w.slot(im,third_key) is not None and w.object_state(im,radio,2))
                        open_native_global_menu();time.sleep(2);grab("spieler-speichermenue")
                        verify_global_menu_ready(output/"scummvm-spieler-speichermenue.png")
                        verify_save_menu_open(output/"scummvm-spieler-vor-speichern.png",output/"scummvm-spieler-speichermenue.png")
                        _click(512,367);time.sleep(2);_click(298,285);time.sleep(2)
                        subprocess.run(["xdotool","type","--clearmodifiers","--delay","60","Sternzeichen nach Rettung"],check=True)
                        _click(618,414);slot=saves/"tentacle.s01"
                        wait("spieler-gespeichert",lambda im:slot.is_file() and slot.stat().st_size>0 and w.slot(im,third_key) is not None and world_offset(im,signal)==0)
                        result["native_save_sha256"]=sha256(slot.read_bytes()).hexdigest()
                        first_pid=process.pid
                        process.terminate();process.wait(timeout=10)
                        pcm.unlink(missing_ok=True)
                        process=subprocess.Popen([*args,"--save-slot=1","tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
                        assert process.pid!=first_pid
                        restored=wait("spieler-nach-neustart-geladen",lambda im:art_ready(im,signal) and w.slot(im,third_key) is not None and w.object_state(im,radio,2),45)
                        assert all(w.slot(restored,x) is not None for x in (key.id,disc,"ItemCalibration","ItemWeatherStrip","ItemPolarisLens",evidence,third_key))
                        assert (w.slot(restored,fuse) is None)==bool(player_feedback)
                        assert sha256(slot.read_bytes()).hexdigest()==result["native_save_sha256"]
                        result["native_restart_inventory_and_rescued_state"]=True
                        park()
                        click((68,174));click(w.slot(restored,third_key));park()
                        def clue(im):
                            left=world_offset(im,signal)
                            count,box=caption(im,signal,left,color,radio)
                            if count>80 and box and 2<box[0]<=box[2]<318:
                                result["reloaded_key_look_caption_pixels"]=int(count)
                                result["reloaded_key_look_caption_box"]=box
                                return True
                            return False
                        wait("spieler-archivschluessel-gelesen",clue,25)
                        time.sleep(8)
                    transition(signal,relay,"maschinenraum-nach-rettung")
                    im,left=seek_world(gate_obj.x+gate_obj.width//2,relay)
                    assert w.slot(im,third_key) is not None and w.object_state(im,third_gate,1,left)
                    click((108,160));click(w.slot(im,third_key));click(w.target(third_gate,left));park()
                    opened=wait("archivgang-offen",lambda im:(off:=world_offset(im,relay)) is not None and w.object_state(im,third_gate,2,off),30)
                    assert opened is not None
                    result["epilogue_gate_open"]=True
                    if player_feedback:time.sleep(5)
                    first_dawn=transition(relay,dawn,"morgenarchiv-original")
                    check_art(first_dawn,dawn)
                    if player_feedback:witness_cycle(dawn,"morgenlicht-animation")
                    assert w.slot(first_dawn,third_key) is not None and w.object_state(first_dawn,third_goal,1)
                    result["dawn_archive_audio"]=room_music("DawnArchiveScore",others=("RelayRoomScore",))
                    returned=transition(dawn,relay,"morgenarchiv-rueckweg")
                    assert w.slot(returned,third_key) is not None
                    final_room=transition(relay,dawn,"morgenarchiv-erneut")
                    result["epilogue_return_route"]=True
                    assert w.slot(final_room,third_key) is not None and w.object_state(final_room,third_goal,1)
                    final_voice_start=mark()
                    click((108,160));click(w.slot(final_room,third_key));click(w.target(third_goal));park()
                    def book_open(im):
                        left=world_offset(im,dawn)
                        if left is None or not w.object_state(im,third_goal,2,left):return False
                        count,box=caption(im,dawn,left,color,third_goal)
                        if count>80 and box and 2<box[0]<=box[2]<318:
                            result["epilogue_final_caption_pixels"]=int(count);return True
                        return False
                    wait("morgenarchiv-sternbuch-offen",book_open,35)
                    result["third_chapter_completed_in_game"]=True
            process.wait(timeout=20);assert process.returncode==0
            if epilogue:
                final_voice=next(t for t in targets if "den Menschen den Weg zu zeigen" in t.text)
                audio=read(final_voice_start);retain("neues-spielende-actual",audio)
                assert recorded_voice(sounds[final_voice.sound_id],audio),final_voice.text
                result["epilogue_final_voice"]=final_voice.sound_id
            result.update({"independent_story_completed":True,"visible_comet_state":True,"native_ending_clean":True,"passed":True})
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=8)
            (output/"completed.json").write_text(json.dumps(result,indent=2))
    pcm.unlink(missing_ok=True)
if __name__=="__main__":play(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])






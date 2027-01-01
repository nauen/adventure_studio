"""Play the bound new archive image and call-sign prerequisite in stock ScummVM."""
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

def play(archive,output,logbook=True,reward=True):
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
    room_by_id={r.name:r for r in model.rooms}
    hut,start,goal,archive=(room_by_id[n] for n in (HUT,START,GOAL,ARCHIVE))
    assert model.rooms[0].name==HUT and set(room_by_id)=={HUT,START,GOAL,ARCHIVE}
    assert start.authored_background and goal.authored_background and model.ego_costume=="MaraOriginal"
    assert w.actors["SpeakerFenna"].costume=="FennaOriginal" and w.actors["SpeakerFenna"].talk_hotspot=="Fenna"
    targets=voice_targets(raw);assert len(targets)==1 and targets[0].sound_id
    key=next(h for h in start.hotspots if h.id=="ItemSchluessel")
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
        # Compare the actual room paint including the deliberately authored
        # new visible doorway (not the former wooden panel behind it).
        # The approved native object state must match independently too.
        expected=w.back[r.name]
        if r.name==HUT:
            assert w.object_state(im,ARCHIVE_ENTRY,1,left)
            _,doorway=w.objects[ARCHIVE_ENTRY]
            assert doorway.object_background_key is None
            expected=expected.copy()
            indexes=np.frombuffer(doorway.image_state(1).pixels,np.uint8).reshape(doorway.height,doorway.width)
            expected[doorway.y:doorway.y+doorway.height,doorway.x:doorway.x+doorway.width]=np.array(r.palette,dtype=np.int16)[indexes]
        for off in range(0,320,8):
            assert w.close(im[38:65:3,off:off+8:2],expected[38:65:3,left+off:left+off+8:2]).mean()>.65,(r.name,off)
    def hut_bottom_intact(im):
        # The old default inverse-iris transition displayed the previous
        # room across the last eight stage rows. Compare the entire band,
        # not just the stable upper artwork used for camera recognition.
        return all(w.close(im[y,:320],w.back[HUT][y,:320]).mean()>=.95
                   for y in range(136,144))
    env={**os.environ,"SDL_AUDIODRIVER":"disk","SDL_DISKAUDIOFILE":str(pcm.resolve())}
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen(["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2",
                "--config="+str(output.resolve()/"scummvm.ini"),"--path="+str(data.resolve()),"tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            first=wait("funkwache-original",lambda im:w.in_room(im,HUT) and hut_bottom_intact(im),40)
            check_art(first,hut)
            assert w.object_state(first,HUTKEY,1) and w.slot(first,HUTKEY) is None
            assert w.object_state(first,HUTDOOR,1)
            _walk_click(*at(w.target(HUTDOOR)));time.sleep(4);park()
            first=grab("funkwache-locked")
            assert w.in_room(first,HUT) and w.slot(first,HUTKEY) is None and w.object_state(first,HUTDOOR,1)
            click((68,160));click(w.target(HUTKEY));park()
            first=wait("funkwache-key-owned",lambda im:w.in_room(im,HUT) and w.slot(im,HUTKEY) is not None,20)
            point=w.slot(first,HUTKEY)
            click((108,160));click(point);click(w.target(HUTDOOR));park()
            time.sleep(3)
            opened=grab("funkwache-door-opened")
            if w.in_room(opened,HUT):
                assert w.object_state(opened,HUTDOOR,2)
                _walk_click(*at(w.target(HUTDOOR)))
            im=wait("kai-arrival",lambda im:w.in_room(im,START),40)
            result["new_start_key_required"]=True
            assert w.slot(im,HUTKEY) is not None and w.slot(im,SLIP) is None
            # Camera follows the player; bring the actual boat into view
            # before verifying its locked state and approaching Fenna.
            for attempt in range(4):
                left=w.camera(im,START);assert left is not None
                if door.x+door.width//2>=left:break
                _walk_click(*at((12,125)));time.sleep(2);im=grab("kai-walk-left")
            else:raise AssertionError("Boat does not enter the viewport")
            im=wait("kai-original",lambda im:w.in_room(im,START) and w.actor(im,"SpeakerFenna",left=w.camera(im,START),goal=211),40)
            check_art(im,start);assert w.slot(im,key.id) is None
            # The actual authored bar must match the dark warm original style,
            # not the blue/magenta fixture palette.
            assert w.close(im[151:198,270:315],np.array((32,42,51)),5).mean()>.90
            assert np.count_nonzero(w.close(im[156:200,:150],np.array((243,219,183)),8))>60
            result["original_action_bar_visible"]=True
            _walk_click(*at((door.x+door.width//2-w.camera(im,START),door.y+door.height//2)));time.sleep(4);park()
            im=grab("boot-locked-before-dialogue");assert w.in_room(im,START) and w.slot(im,key.id) is None
            # The actual original room theme must still be playing beyond
            # the accepted source length; do not score generic non-silence.
            duration=(len(sounds["StartKaiWache"])-33)/11025
            time.sleep(duration+1);a=mark();time.sleep(6);b=mark()
            audio=read(a,b);retain("kai-music-after-loop",audio)
            result["room_music"]=assert_source(audio,("StartKaiWache",sounds["StartKaiWache"]),())
            before=grab("fenna-before-talk");assert w.actor(before,"SpeakerFenna",left=w.camera(before,START),goal=211)
            click((55,188))
            xy=at((211-w.camera(before,START),116));subprocess.run(["xdotool","mousemove","--sync",str(xy[0]),str(xy[1])],check=True)
            time.sleep(.65);grab("fenna-hover")
            begin=mark();subprocess.run(["xdotool","click","1"],check=True);time.sleep(.4);park()
            spoken=False;owned=False;until=time.monotonic()+12
            caption_best=0;caption_box=None
            while time.monotonic()<until:
                im=grab("fenna-speech-sample")
                left=w.camera(im,START)
                if left is None:
                    # A caption can cover the normal upper camera probes.
                    # Infer the viewport from unaffected lower landscape.
                    xx,yy=np.meshgrid(np.arange(5,316,9),[40,48,56,64])
                    xx=xx.ravel();yy=yy.ravel();world=w.back[START]
                    offsets=np.arange(world.shape[1]-320+1)
                    scores=w.close(world[yy[None,:],xx[None,:]+offsets[:,None]],im[yy,xx][None,:]).mean(axis=1)
                    best=int(np.argmax(scores))
                    if scores[best]>=.76:left=int(offsets[best])
                if left is not None:
                    # Match actual new warm glyphs above the actors against
                    # the corresponding painted world, independent of movement.
                    upper=im[:70]
                    ink=(w.close(upper,np.array((243,219,183)),10) |
                         w.close(upper,np.array((255,226,166)),10))
                    m=ink&~w.close(upper,w.back[START][:70,left:left+320],18)
                    m[:10,:]=False
                    ys,xs=np.nonzero(m)
                    if len(xs)>caption_best:
                        caption_best=len(xs)
                        caption_box=(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
                        Image.fromarray(im.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-fenna-dialogue.png")
                    if len(xs)>120 and xs.min()>2 and xs.max()<318:
                        spoken=True
                if w.slot(im,key.id) is not None:owned=True
                time.sleep(.16)
            end=mark();actual=read(begin,end);retain("fenna-voice",actual)
            result["caption_pixels"]=caption_best;result["caption_box"]=caption_box
            result["voice_source_matched"]=bool(recorded_voice(voc,actual));result["key_after_talk"]=owned
            assert spoken,f"First dialogue subtitle not visible: {caption_best} pixels, box {caption_box}"
            assert result["voice_source_matched"],"First dialogue recording not heard"
            assert owned,"The actual conversation did not grant the inventory key"
            im=grab("gift-inventory");point=w.slot(im,key.id);assert point is not None
            result.update({"new_dialogue_visible":True,"new_dialogue_voice_native":True,"gift_received_only_after_talk":True})
            def door_position(frame):
                left=w.camera(frame,START);assert left is not None
                center=door.x+door.width//2-left
                assert 0<=center<320,(center,left)
                return center,door.y+door.height//2
            # If walking to the speaker scrolled the boat offscreen, walk
            # back into its visible viewport before choosing the inventory verb.
            for attempt in range(3):
                now=grab("geh-zum-boot");left=w.camera(now,START);assert left is not None
                if door.x+door.width//2>=left:break
                _walk_click(*at((12,125)));time.sleep(2)
            else:raise AssertionError("Native boat entrance never became visible")
            click((108,160));click(point);click(door_position(grab("boot-use-target")));time.sleep(3)
            opened=grab("boot-unlocked")
            if w.in_room(opened,START):
                _walk_click(*at(door_position(opened)))
            arrived=wait("kajute-end",lambda im:w.in_room(im,GOAL),40)
            check_art(arrived,goal);time.sleep(2)
            if logbook:
                # The earlier entrance is an ordinary passage now. Access
                # alone cannot end the game; the visible chest is still closed.
                obj="DoorLocalLogbuch"
                initial=grab("kajute-logbuch-closed")
                assert process.poll() is None and w.in_room(initial,GOAL)
                assert w.object_state(initial,obj,1) and w.slot(initial,key.id) is not None
                assert goal.goal_text is None
                if reward:
                    assert w.slot(initial,"ItemLogbuch") is None
                    assert not w.object_state(initial,"ItemLogbuch",1)
                    result["reward_hidden_before_solution"]=True
                # The Look response clues the same key without a walkthrough.
                click((55,174));click(w.target(obj))
                # The fixed actor caption overlaps the original upper camera
                # probes. Identify this room using stable paint below the chest.
                def cabin(frame):
                    xx,yy=np.meshgrid(np.arange(5,316,9),[104,112,120,128])
                    return w.close(frame[yy,xx],w.back[GOAL][yy,xx]).mean()>=.76
                def caption(frame,opened=False):
                    if not cabin(frame):return 0
                    upper=frame[:72]
                    # The pinned native bootstrap sets Ego's talk color to
                    # BEASTY_COLOR (palette slot 7), not Fenna's slot 15.
                    # Read the actual room's authored runtime color for it.
                    ink=w.close(upper,ego_ink,10)
                    added=ink&~w.close(upper,w.back[GOAL][:72,:320],18)
                    added[:10,:]=False
                    # Only exclude actually changed image pixels after opening;
                    # speech can overlap the closed chest or its surroundings.
                    if opened:
                        _,h=w.objects[obj]
                        pal=np.array(goal.palette,dtype=np.int16)
                        original=pal[np.frombuffer(h.image_state(1).pixels,np.uint8).reshape(h.height,h.width)]
                        revealed=pal[np.frombuffer(h.image_state(2).pixels,np.uint8).reshape(h.height,h.width)]
                        end=min(72,h.y+h.height)
                        added[h.y:end,h.x:h.x+h.width]&=w.close(original[:end-h.y],revealed[:end-h.y],16)
                    return int(np.count_nonzero(added))
                ego_colors=[(step["red"],step["green"],step["blue"])
                            for cue in json.loads(raw)["room_cues"]
                            if cue["room"]==GOAL and cue.get("start_on_entry")
                            for step in cue["steps"]
                            if step["type"]=="room_color" and step["index"]==7]
                assert ego_colors==[(197,179,148)],ego_colors
                ego_ink=np.array(ego_colors[0])
                best=0
                trace=0
                last_change=None
                def clue_visible(frame):
                    nonlocal best,trace,last_change
                    count=caption(frame)
                    # Preserve any actual new upper-screen drawing even if
                    # the declared color differs, for visual diagnosis.
                    upper=frame[10:64].copy()
                    change=~w.close(upper,w.back[GOAL][10:64,:320],18)
                    if trace<12 and np.count_nonzero(change)>120 and (
                            last_change is None or np.count_nonzero(change!=last_change)>40):
                        Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/f"scummvm-clue-trace-{trace:02d}.png")
                        trace+=1
                        last_change=change
                    if count>best:
                        best=count
                        Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-logbuch-clue-best.png")
                        print("Native clue caption pixels:",best,flush=True)
                    return count>90
                clue=wait("logbuch-schloss-hinweis",clue_visible,15)
                result["clue_caption_pixels"]=caption(clue)
                assert w.object_state(clue,obj,1)
                current=wait("logbuch-before-key",lambda frame:cabin(frame) and caption(frame)<35,20)
                assert process.poll() is None and w.object_state(current,obj,1)
                key_pos=w.slot(current,key.id);assert key_pos is not None
                click((108,160));click(key_pos);click(w.target(obj))
                deadline=time.monotonic()+20
                payoff=None
                while time.monotonic()<deadline and process.poll() is None:
                    frame=grab("logbuch-state-sample")
                    if cabin(frame) and w.object_state(frame,obj,2) and caption(frame,True)>90:
                        payoff=frame
                        Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-logbuch-payoff.png")
                        result["payoff_caption_pixels"]=caption(frame,True);break
                    time.sleep(.12)
                assert payoff is not None,"No simultaneous painted open chest and readable earned ending"
                assert w.slot(payoff,key.id) is not None
                if reward:
                    book="ItemLogbuch";chart="DoorLocalHafenkarte";back="Back2"
                    assert process.poll() is None
                    obtained=wait("logbuch-inventar",lambda frame:cabin(frame) and w.slot(frame,book) is not None,15)
                    assert w.object_state(obtained,obj,2)
                    result["reward_received_after_solution"]=True
                    returned=wait("logbuch-vor-rueckweg",lambda frame:cabin(frame) and caption(frame,True)<35,20)
                    assert w.slot(returned,book) is not None
                    _walk_click(*at(w.target(back)))
                    home=wait("logbuch-am-kai",lambda im:w.in_room(im,START),40)
                    point=w.slot(home,book);assert point is not None
                    result["native_return_with_reward"]=True
                    left=w.camera(home,START);assert left is not None
                    assert w.object_state(home,chart,1,left)
                    assert w.slot(home,SLIP) is None
                    # Compare the portable book against the actual painted chart.
                    click((108,160));click(point);click(w.target(chart,left))
                    def harbor_caption(frame):
                        world=w.back[START]
                        xx,yy=np.meshgrid(np.arange(5,316,9),[80,104,112,120,128])
                        xx=xx.ravel();yy=yy.ravel();lefts=np.arange(world.shape[1]-320+1)
                        scores=w.close(world[yy[None,:],xx[None,:]+lefts[:,None]],frame[yy,xx][None,:]).mean(axis=1)
                        best=int(np.argmax(scores))
                        if scores[best]<.76:return 0,None,False
                        offset=int(lefts[best])
                        state_ok=w.object_state(frame,chart,2,offset)
                        top=frame[:72]
                        added=w.close(top,ego_ink,10)&~w.close(top,world[:72,offset:offset+320],18)
                        added[:10]=False
                        return int(np.count_nonzero(added)),offset,state_ok
                    deadline=time.monotonic()+25
                    finish=None
                    best_chart_caption=0
                    while time.monotonic()<deadline and process.poll() is None:
                        frame=grab("hafenkarte-state-sample")
                        count,left,state_ok=harbor_caption(frame)
                        if count>best_chart_caption:
                            best_chart_caption=count
                            Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-hafenkarte-caption-best.png")
                            print("Native chart caption pixels:",count,"visible state:",state_ok,flush=True)
                        if count>90 and state_ok:
                            finish=frame
                            result["linked_goal_caption_pixels"]=count
                            Image.fromarray(frame.astype(np.uint8)).resize((640,400),Image.Resampling.NEAREST).save(output/"scummvm-hafenkarte-payoff.png")
                            break
                        time.sleep(.12)
                    assert finish is not None,"No actual resolved chart image and readable final payoff"
                    assert w.slot(finish,book) is not None
                    result["portable_reward_used_at_linked_goal"]=True
                    received=wait("kurszettel-im-inventar",lambda frame: w.in_room(frame,START) and w.slot(frame,SLIP) is not None,20)
                    assert w.slot(received,book) is not None
                    result["course_slip_earned_at_chart"]=True
                    clear=wait("kurszettel-rueckweg",lambda frame:w.in_room(frame,START) and harbor_caption(frame)[0]<35,20)
                    left=w.camera(clear,START);assert left is not None
                    assert 0<=w.objects[RETURN][1].x+w.objects[RETURN][1].width//2-left<320
                    _walk_click(*at(w.target(RETURN,left)))
                    back=wait("funkwache-returned",lambda frame:w.in_room(frame,HUT) and w.slot(frame,SLIP) is not None and hut_bottom_intact(frame),40)
                    check_art(back,hut);assert w.object_state(back,RADIO,1)
                    result["native_return_to_new_start"]=True
                    result["returned_stage_bottom_pixel_match"]=[float(w.close(back[y,:320],w.back[HUT][y,:320]).mean()) for y in range(136,144)]
                    assert w.slot(back,CALLCARD) is None
                    click((108,160));click(w.slot(back,SLIP));click(w.target(RADIO));park()
                    time.sleep(4)
                    denied=grab("funkwache-radio-without-callsign")
                    assert process.poll() is None and w.in_room(denied,HUT) and w.object_state(denied,RADIO,1)
                    assert w.slot(denied,CALLCARD) is None
                    result["radio_denied_without_callsign"]=True
                    # The actually painted doorway is the new authored route.
                    _walk_click(*at(w.target(ARCHIVE_ENTRY)))
                    def archive_ready(frame):
                        left=w.camera(frame,ARCHIVE)
                        if left is None:return False
                        return all(w.close(frame[y,:320],w.back[ARCHIVE][y,left:left+320]).mean()>=.95
                                   for y in range(136,144))
                    inside=wait("funkarchiv-doorway-room",lambda im:archive_ready(im) and
                                w.object_state(im,CALLCARD,1,w.camera(im,ARCHIVE)),40)
                    check_art(inside,archive)
                    left=w.camera(inside,ARCHIVE);card=w.objects[CALLCARD][1]
                    assert 0<=card.x-left<320 and card.y+card.height<=144
                    assert archive.authored_background and w.slot(inside,CALLCARD) is None
                    result["approved_landmark_visible_above_verbs"]=True
                    click((68,160));click(w.target(CALLCARD,left));park()
                    owned=wait("funkarchiv-callsign-owned",lambda frame:w.in_room(frame,ARCHIVE) and
                               w.slot(frame,CALLCARD) is not None,25)
                    left=w.camera(owned,ARCHIVE);assert left is not None
                    assert w.object_state(owned,CALLCARD,0,left)
                    result["archive_pickup_from_approved_room"]=True
                    for attempt in range(3):
                        left=w.camera(owned,ARCHIVE);assert left is not None
                        if w.objects[ARCHIVE_RETURN][1].x+w.objects[ARCHIVE_RETURN][1].width//2>=left:break
                        _walk_click(*at((12,132)));time.sleep(2);owned=grab("funkarchiv-walk-left")
                    else:raise AssertionError("Native archive exit did not enter view")
                    _walk_click(*at(w.target(ARCHIVE_RETURN,left)))
                    back=wait("funkwache-returned-with-callsign",lambda frame:w.in_room(frame,HUT) and
                              w.slot(frame,CALLCARD) is not None and hut_bottom_intact(frame),40)
                    assert w.slot(back,SLIP) is not None and w.object_state(back,RADIO,1)
                    result["archive_return_with_required_callsign"]=True
                    click((108,160));click(w.slot(back,SLIP));click(w.target(RADIO));park()
                    def hut_scene(frame):
                        xx,yy=np.meshgrid(np.arange(5,316,9),[104,112,120,128])
                        return w.close(frame[yy,xx],w.back[HUT][yy,xx]).mean()>=.76
                    def final_caption(frame):
                        if not hut_scene(frame):return 0
                        upper=frame[:72]
                        added=w.close(upper,ego_ink,10)&~w.close(upper,w.back[HUT][:72,:320],18)
                        added[:10,:]=False
                        return int(np.count_nonzero(added))
                    complete=wait("funkwache-green-radio-and-caption",lambda frame:hut_scene(frame) and w.object_state(frame,RADIO,2) and final_caption(frame)>90 and hut_bottom_intact(frame),25)
                    result["radio_final_caption_pixels"]=final_caption(complete)
                    result["radio_signal_green"]=True
                # Existing terminal native EndGame yields a clean interpreter
                # exit after the caption, rather than an entry-room ending.
                process.wait(timeout=20)
                assert process.returncode==0
                result.update({"cabin_playable_before_puzzle":True,"key_clue_visible":True,
                               "logbook_open_visible":True,"earned_ending_clean_exit":True})
            else:
                grab("goal-final")
            result.update({"locked_before_gift":True,"goal_room_reached":True,"original_art_undamaged":True,"passed":True})
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=8)
            (output/"completed.json").write_text(json.dumps(result,indent=2))
    pcm.unlink(missing_ok=True)
START,GOAL,HUT="StartKai","GoalKajute","WatchHut"
HUTKEY,HUTDOOR,SLIP,RETURN,RADIO="ItemOfficeKey","DoorRouteOfficeExit","ItemCourseSlip","BackRouteOfficeExit","DoorLocalFunkruf"
ARCHIVE,CALLCARD,ARCHIVE_ENTRY,ARCHIVE_RETURN="SignalArchiv","ItemCallCard","DoorRouteArchivWeg","BackRouteArchivWeg"
if __name__=="__main__":
    play(Path(sys.argv[1]),Path(sys.argv[2]))

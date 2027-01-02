"""Play the actual original Professor Studio ZIP in unmodified stock ScummVM.

Three materially distinct clue paths, two endings, and a native checkpoint.
Measure the real exported art rather than fixture colors or coordinates.
"""
import json, os, subprocess, sys, time
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from PIL import Image, ImageChops

from adventure_studio.scumm_dialogue_probe import _capture, _click, _walk_click, _push_terminal
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready, verify_save_menu_open


def play(archive,output,route):
    output.mkdir(parents=True,exist_ok=True)
    data=output/"game";data.mkdir(exist_ok=True)
    with ZipFile(archive) as source:
        for name in ("tentacle.000","tentacle.001","project.json","game-goal.json","monster.sou","tentacle.sou"):
            if name in source.namelist():(data/name).write_bytes(source.read(name))
    raw=(data/"project.json").read_text()
    model=parse_document(raw)
    from adventure_studio.studio_role_voices import voice_targets
    from professor_audio_witness import NativeProfessorAudio, RATE, FRAME, segment
    available_sounds={s.id for s in model.sound_assets}
    drama=os.environ.get("PROFESSOR_DRAMA")=="1"
    feedback=os.environ.get("PROFESSOR_FEEDBACK")=="1"
    audio_required=os.environ.get("PROFESSOR_AUDIO")=="1"
    if feedback:assert audio_required and drama
    if drama:
        assert audio_required
        plan=json.loads((Path(__file__).resolve().parents[1]/"examples/professor_chapter/decision/decision-authoring-plan.json").read_text())
        by_sequence={b["sequence"]:[x["text"] for x in b["steps"] if x["kind"]=="Gesprochene Zeile"] for b in plan["blocks"]}
        by_text={t.text:t.id for t in voice_targets(raw)}
        assert len({text for lines in by_sequence.values() for text in lines})==10
        assert all(text in by_text for lines in by_sequence.values() for text in lines)
    if audio_required:
        assert all(r.name+"Originalmusik" in available_sounds for r in model.rooms)
        voices={t.id:t.sound_id for t in voice_targets(raw)}
        assert len(voices)==(35 if feedback else 30 if drama else 20) and all(voices.values())
        audio=NativeProfessorAudio(model,output/"scummvm-audio.pcm")
    else:
        audio=None
        voices={}
    def audio_mark():return audio.start() if audio else None
    def heard(label,key,begin):
        if audio:
            time.sleep(.2)
            audio.voice(label,voices[key],begin)
    def room_music(name,long=False):
        if audio and route=="archive" and f"room:{name}" not in audio.evidence:
            clear_text("music-"+name+"-ready",name)
            time.sleep(1)
            start=audio.start()
            time.sleep(50 if long else 8)
            audio.room(name,start)
            if long:
                # Both authored scores are under 43 seconds. This separate
                # capture is wholly after one complete source and verifies the actual loop.
                audio.room(name,start+43*RATE*FRAME)
                audio.evidence["office_beyond_source_duration"]=True
    assert model.ego_costume=="IdaFalk" and len(model.rooms)==4
    rooms={r.name:r for r in model.rooms}
    objects={h.id:(r,h) for r in model.rooms for h in r.hotspots}
    actors={a.id:a for a in model.actors};costumes={c.name:c for c in model.costumes}
    player_feedback=[]
    if feedback:
        from author_professor_feedback import PORTAL_LABELS,DOOR_HINT,DECISION_HINT,CLUES
        assert model.classic_presentation.return_label=="Ausgang" and model.classic_presentation.use_with=="mit"
        assert {k:h.label for k,(r,h) in objects.items() if h.exit_destination}==PORTAL_LABELS
        indexed_fallbacks={seq.hotspot_id:(i,seq) for i,seq in enumerate(model.interaction_sequences)
                           if seq.verb=="ASUnhandledObjectAction"}
        assert set(indexed_fallbacks)=={"Door3","PublishResearch","ProtectResearch"}
        assert all(seq.fallback_when_unmatched for seq in model.interaction_sequences
                   if (seq.hotspot_id,seq.verb) in (("Door3","WalkTo"),("PublishResearch","Push"),("ProtectResearch","Push")))
        assert all(seq.requires_inventory==("Archive::LabPass",) for seq in model.interaction_sequences
                   if seq.hotspot_id=="Door3" and seq.verb=="WalkTo")
        for identity,(i,seq) in indexed_fallbacks.items():
            text=DOOR_HINT if identity=="Door3" else DECISION_HINT
            assert len(seq.steps)==1 and seq.steps[0].text==text and seq.steps[0].sound_id
        for room in model.rooms:
            sound=audio.sounds[room.name+"Originalmusik"]
            assert sound[30]==206 and len(sound)==800033 # 40 s, native 20 kHz PCM VOC
    assert len(costumes["IdaFalk"].frames)==24
    assert all(len(costumes[a.costume].frames)>=4 for a in actors.values())
    def at(x,y):return 192+2*x,184+2*y
    def close(a,b,t=9):return max(abs(x-y) for x,y in zip(a,b))<=t
    def frame(label):
        _capture(output,label)
        return Image.open(output/f"scummvm-{label}.png").convert("RGB")
    def room_rgb(room,x,y):return room.palette[room.pixels[y*320+x]]
    sites={}
    for name,r in rooms.items():
        others=[o for o in rooms.values() if o.name!=name]
        sites[name]=[(x,y) for x in range(9,313,7) for y in range(57,80,5)
                    if all(not (h.x<=x<h.x+h.width and h.y<=y<h.y+h.height) for h in r.hotspots)
                    and all(not close(room_rgb(r,x,y),room_rgb(o,x,y)) for o in others)]
        assert len(sites[name])>25,name
    def room_is(im,name):
        points=sites[name]
        return sum(close(im.getpixel(at(x,y)),room_rgb(rooms[name],x,y)) for x,y in points)>=.78*len(points)
    def verbs_visible(im):
        return sum(close(im.getpixel(at(x,y)),(246,218,180)) for x in range(10,155) for y in range(156,196))>100
    def undamaged(im,name):
        # The previous real game had purple verbs against a bright blue bar.
        # Assert the native presentation, not just the saved palette cues.
        ui=[im.getpixel(at(x,y)) for x in range(10,155) for y in range(156,196)]
        assert sum(close(pixel,(43,37,30)) for pixel in ui)>.65*len(ui), (name,"classic bar background")
        assert verbs_visible(im), (name,"readable classic verbs")
        r=rooms[name];bad=[]
        for left in range(0,320,8):
            points=[(x,y) for x in range(left,left+8,2) for y in range(18,50,3)
                    if all(not(h.x<=x<h.x+h.width and h.y<=y<h.y+h.height) for h in r.hotspots)]
            if points and sum(close(im.getpixel(at(x,y)),room_rgb(r,x,y)) for x,y in points)<.72*len(points):
                bad.append(left)
        assert not bad,(name,"damaged background strips",bad)
    def wait(label,predicate,seconds=32):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            assert process.poll() is None,(label,"ScummVM exited")
            im=frame(label)
            if predicate(im):return im
            time.sleep(.28)
        raise AssertionError(f"Native Professor milestone absent: {route}/{label}")
    def click(xy,delay=.3):
        _click(*xy);time.sleep(delay)
    def park():
        subprocess.run(["xdotool","mousemove","210","200"],check=True)
    def target(identity):
        r,h=objects[identity]
        return at(h.x+h.width//2,h.y+h.height//2)
    def npc_target(identity):
        a=actors[identity]
        return at(a.x,a.y-18)
    def object_match(im,identity,state=1,changed=False):
        r,h=objects[identity];bmp=h.image_state(state).pixels
        indices=[i for i,v in enumerate(bmp) if h.object_background_key is None or v!=h.object_background_key]
        if changed:
            if len(tuple(h.image_states()))>1:
                other=h.image_state(3-state).pixels
                indices=[i for i in indices if bmp[i]!=other[i]]
            else:
                indices=[i for i in indices if not close(r.palette[bmp[i]],room_rgb(r,h.x+i%h.width,h.y+i//h.width))]
        if not indices:return False
        return sum(close(im.getpixel(at(h.x+i%h.width,h.y+i//h.width)),r.palette[bmp[i]]) for i in indices)>=.70*len(indices)
    def background_revealed(im,identity):
        r,h=objects[identity];bmp=h.image_state(1).pixels
        indices=[i for i,v in enumerate(bmp) if not close(r.palette[v],room_rgb(r,h.x+i%h.width,h.y+i//h.width))]
        assert len(indices)>8,identity
        return sum(close(im.getpixel(at(h.x+i%h.width,h.y+i//h.width)),room_rgb(r,h.x+i%h.width,h.y+i//h.width))
                   for i in indices)>=.75*len(indices)
    def actor_match(im,identity):
        a=actors[identity];c=costumes[a.costume]
        idle=c.frames[0];visible=[i for i,v in enumerate(idle.pixels) if v]
        return sum(close(im.getpixel(at(a.x+idle.offset_x+i%idle.width,a.y+idle.offset_y+i//idle.width)),
                         c.palette[c.palette_first+idle.pixels[i]]) for i in visible)>=.64*len(visible)
    def hero_match(im,x,y):
        c=costumes["IdaFalk"]
        for f in c.frames:
            if "Idle" not in f.id:continue
            visible=[i for i,v in enumerate(f.pixels) if v]
            for dx in range(-3,4):
                if sum(close(im.getpixel(at(x+dx+f.offset_x+i%f.width,y+f.offset_y+i//f.width)),
                             c.palette[c.palette_first+f.pixels[i]]) for i in visible)>=.66*len(visible):
                    return True
        return False
    def ink(im,name):
        r=rooms[name];result=set()
        for y in range(17,70):
            for x in range(8,312):
                rgb=im.getpixel(at(x,y))
                if (close(rgb,(246,218,180),12) or close(rgb,(212,234,219),12)) and not close(rgb,room_rgb(r,x,y),22):
                    result.add((x,y))
        return result
    def caption(im,name):return len(ink(im,name))>=25
    def clear_text(label,name):
        # Wait on the actual native glyphs, rather than issue input during an
        # active reply. Multiple samples also avoid a transient line change.
        count=0
        def quiet(im):
            nonlocal count
            count=count+1 if room_is(im,name) and len(ink(im,name))<9 and verbs_visible(im) else 0
            return count>=2
        return wait(label,quiet)
    def speak(identity,label):
        name=actors[identity].room
        clear_text(label+"-ready",name)
        begin=audio_mark()
        click((330,560));click(npc_target(identity));park()
        image=wait(label+"-caption",lambda im:room_is(im,name) and caption(im,name))
        text=ink(image,name)
        if drama:
            additions={"archivist-found-place":1,"SpeakerProfessor-learned":6,"SpeakerLabAssistant-learned":8}
            if label=="witness-pass" and route=="notebook":additions[label]=12
            if label in additions:dramatic_line(label,by_sequence[additions[label]][0],begin,name)
        clear_text(label+"-done",name)
        audible_lines={"archivist-card-grant":"room.archive.object.archivist.talk.0",
                       "archivist-found-place":"sequence:1:0",
                       "witness-greeting":"room.cafe.object.witness.talk.0",
                       "witness-pass":"sequence:3:0" if route=="photo" else "sequence:12:0",
                       "SpeakerProfessor-greeting":"room.labor.object.professor.talk.0",
                       "SpeakerLabAssistant-greeting":"room.labor.object.labassistant.talk.0",
                       "SpeakerProfessor-learned":"sequence:6:0",
                       "SpeakerLabAssistant-learned":"sequence:8:0"}
        if label in audible_lines:heard(label,audible_lines[label],begin)
        return text
    def dramatic_line(label, text, begin, name, east=False):
        """Prove the new source voice against the actual audio while text is visible."""
        from adventure_studio.studio_screen_overlay import ScreenOverlayStep
        from play_lighthouse_chapter import recorded_voice
        key=by_text[text]
        sound=audio.sounds[voices[key]]
        end=time.monotonic()+34
        while time.monotonic()<end:
            assert process.poll() is None,(label,"ScummVM exited before spoken consequence")
            im=frame(label+"-new-line")
            glyphs=ink(im,name) if room_is(im,name) else set()
            if len(glyphs)>25 and recorded_voice(sound,segment(audio.path,begin)):
                if east and not professor_east(im):
                    time.sleep(.15)
                    continue
                audio.voice(label+":new-line",voices[key],begin)
                return im
            time.sleep(.35)
        raise AssertionError(f"Native new spoken line not visible/audible: {label}: {text}")

    def professor_east(im):
        a=actors["SpeakerProfessor"];c=costumes[a.costume]
        frames={f.id:f for f in c.frames}
        for name,other in (("EastIdle","Pose0"),("EastSpeak","WestSpeak")):
            f=frames[name];plain=frames[other]
            points=[]
            for j,v in enumerate(f.pixels):
                if not v:continue
                rgb=c.palette[c.palette_first+v]
                if plain.pixels[j] and close(rgb,c.palette[c.palette_first+plain.pixels[j]]):continue
                points.append((a.x+f.offset_x+j%f.width,a.y+f.offset_y+j//f.width,rgb))
            if len(points)>10 and sum(close(im.getpixel(at(x,y)),rgb) for x,y,rgb in points)>=.63*len(points):
                return True
        return False

    def shot_matches(im,shot,*,lower=False):
        from adventure_studio.studio_screen_overlay import overlay_indices
        r=rooms["Labor"]
        pixels=overlay_indices(shot,r.palette,r.palette_cycles)
        pts=[(x,y,pixels[y*320+x]) for y in range(145 if lower else 5,197,7) for x in range(5,316,7)
             if 16<=pixels[y*320+x]<255]
        assert len(pts)>(80 if lower else 250)
        return sum(close(im.getpixel(at(x,y)),r.palette[idx],12) for x,y,idx in pts)/len(pts)

    def item_slot(im,identity):
        r,h=objects[identity];bmp=h.image_state(1).pixels
        pixels=[i for i,v in enumerate(bmp) if v!=0]
        if not pixels:return None
        candidates=[]
        for row in range(2):
            for col in range(4):
                sx,sy=160+40*col+(40-h.width)//2,160+16*row
                score=sum(close(im.getpixel(at(sx+i%h.width,sy+i//h.width)),r.palette[bmp[i]]) for i in pixels)/len(pixels)
                candidates.append((score,at(180+40*col,168+16*row)))
        best,center=max(candidates)
        return center if best>=.68 else None
    carried=[]
    def inventory_ok(im):
        return all(item_slot(im,identity) is not None for identity in carried)
    def pick(identity,label):
        r,h=objects[identity];name=r.name
        before=clear_text(label+"-ready",name)
        assert object_match(before,identity),(identity,"original prop not visible")
        click((328,506));click(target(identity));park()
        after=wait(label,lambda im:room_is(im,name) and item_slot(im,identity) is not None
                   and not object_match(im,identity))
        carried.append(identity);clear_text(label+"-done",name)
        assert inventory_ok(after),carried
    def show(item,character,label):
        name=actors[character].room
        im=clear_text(label+"-ready",name)
        point=item_slot(im,item)
        assert point,item
        begin=audio_mark()
        click((408,506));click(point);click(npc_target(character));park()
        def actual_response(im):
            if not (room_is(im,name) and caption(im,name) and inventory_ok(im)):
                return False
            if label!="SpeakerLabAssistant-notebook":
                return True
            # The actual scripted "Ich zeige das Notizbuch." precedes the
            # 106-character assistant reply. Wait for the reply, not the
            # earlier short player's caption. Retain the multiline check.
            glyphs=ink(im,name)
            return (len(glyphs)>250 and max(x for x,y in glyphs)<305
                    and max(y for x,y in glyphs)-min(y for x,y in glyphs)>=15)
        response=wait(label+"-response",actual_response)
        if drama and label=="witness-photo":
            dramatic_line(label,by_sequence[2][0],begin,name)
        clear_text(label+"-finished",name)
        audible_lines={"witness-photo":"sequence:2:1",
                       "SpeakerProfessor-notebook":"sequence:5:1",
                       "SpeakerLabAssistant-notebook":"sequence:7:1"}
        if label in audible_lines:heard(label,audible_lines[label],begin)
        if feedback and label in ("witness-photo","witness-notebook"):
            # New clue spell-out must actually be heard, not just stored.
            seq_id=2 if label=="witness-photo" else 11
            seq=model.interaction_sequences[seq_id]
            heard(label+":next-action",f"sequence:{seq_id}:{len(seq.steps)-1}",begin)
            player_feedback.append(label+":next-action")
    def use(item,identity,label):
        r,_=objects[identity];im=clear_text(label+"-ready",r.name)
        pt=item_slot(im,item);assert pt,item
        click((408,506));click(pt);click(target(identity));park()
    def passage(identity,source,dest,label,allowed=True):
        clear_text(label+"-ready",source)
        begin=audio_mark()
        if feedback:
            subprocess.run(["xdotool","mousemove","--sync",*map(str,target(identity))],check=True)
            time.sleep(.45);frame(label+"-zielname")
        _walk_click(*target(identity));park()
        if allowed:
            im=wait(label,lambda im:room_is(im,dest) and inventory_ok(im))
            time.sleep(2)
            settled=clear_text(label+"-settled",dest)
            if identity=="Door3":
                heard(label,"sequence:13:0" if route=="notebook" else "sequence:4:0",begin)
            room_music(dest)
            return settled
        if feedback:
            blocked=wait(label+"-hinweis",lambda im:room_is(im,source) and caption(im,source) and inventory_ok(im))
            glyphs=ink(blocked,source)
            assert len(glyphs)>80 and min(x for x,y in glyphs)>=8 and max(x for x,y in glyphs)<312
            i,seq=indexed_fallbacks[identity]
            clear_text(label+"-hinweis-gelesen",source)
            heard(label+":blocked-hint",f"sequence:{i}:0",begin)
            player_feedback.append(label+":blocked-hint")
        until=time.monotonic()+5
        while time.monotonic()<until:
            assert process.poll() is None
            im=frame(label);assert room_is(im,source) and inventory_ok(im)
            time.sleep(.35)
        return clear_text(label+"-blocked",source)
    def choice(blocked,label):
        # Classic direct answer row is visible only after its real condition.
        first="AnswerAssistant1";second="AnswerAssistant2"
        begin=audio_mark()
        click((330,560));click(npc_target("SpeakerAssistant"));park()
        im=wait(label,lambda im:object_match(im,first) and (not object_match(im,second) if blocked else object_match(im,second)))
        _walk_click(*target(first if blocked else second));park()
        wait(label+"-closed",lambda im:not object_match(im,first) and not object_match(im,second))
        clear_text(label+"-finished","Office")
        heard(label+":greeting","room.office.dialogue.0.opening.0",begin)
        heard(label+":player","room.office.dialogue.0.choice.0.caption" if blocked else "room.office.dialogue.0.choice.1.caption",begin)
        if not blocked:
            heard(label+":reply","room.office.dialogue.0.choice.1.reply.0",begin)
            if audio and route=="archive":
                import wave
                with wave.open(str(output/"gespraech-original-scummvm.wav"),"wb") as w:
                    w.setnchannels(2); w.setsampwidth(2); w.setframerate(RATE)
                    w.writeframes(segment(audio.path,begin))
    def grant_by_talk(actor,item,label):
        im=frame(label+"-before")
        assert item_slot(im,item) is None
        speak(actor,label)
        im=wait(label+"-owned",lambda im:item_slot(im,item) is not None)
        carried.append(item)
        assert inventory_ok(im)
    def block_decision(identity,label):
        before=clear_text(label+"-ready","Labor")
        assert object_match(before,identity,changed=True)
        begin=audio_mark()
        _push_terminal(*target(identity))
        if feedback:
            blocked=wait(label+"-hinweis",lambda im:room_is(im,"Labor") and caption(im,"Labor") and inventory_ok(im))
            assert len(ink(blocked,"Labor"))>80 and not background_revealed(blocked,identity)
            i,seq=indexed_fallbacks[identity]
            clear_text(label+"-hinweis-gelesen","Labor")
            heard(label+":blocked-hint",f"sequence:{i}:0",begin)
            player_feedback.append(label+":blocked-hint")
        until=time.monotonic()+5
        while time.monotonic()<until:
            assert process.poll() is None, "Ending allowed before both briefings"
            im=frame(label)
            assert room_is(im,"Labor") and not background_revealed(im,identity) and inventory_ok(im)
            time.sleep(.3)
        clear_text(label+"-done","Labor")
    def brief_lab():
        im=wait("laboratory-actors",lambda im:room_is(im,"Labor") and verbs_visible(im) and
                actor_match(im,"SpeakerProfessor") and actor_match(im,"SpeakerLabAssistant"))
        undamaged(im,"Labor")
        block_decision("PublishResearch","unbriefed-decision-blocked")
        before={a:speak(a,a+"-greeting") for a in ("SpeakerProfessor","SpeakerLabAssistant")}
        for i,a in enumerate(before):
            show("Notebook",a,a+"-notebook")
            learned=speak(a,a+"-learned")
            assert len(learned^before[a])>=25,f"{a} did not learn from the notebook"
            if i==0:block_decision("ProtectResearch","one-briefing-blocked")
    def finish(identity,label):
        wait(label+"-ready",lambda im:room_is(im,"Labor") and object_match(im,identity,changed=True) and inventory_ok(im))
        begin=audio_mark()
        _push_terminal(*target(identity))
        end=time.monotonic()+45;seen=False
        while time.monotonic()<end and process.poll() is None:
            im=frame(label)
            if room_is(im,"Labor") and background_revealed(im,identity) and caption(im,"Labor"):
                seen=True;break
            time.sleep(.2)
        assert seen,f"No actual illuminated {identity} consequence"
        if drama:
            from adventure_studio.studio_screen_overlay import ScreenOverlayStep
            seq_id=9 if identity=="PublishResearch" else 10
            for index,line in enumerate(by_sequence[seq_id]):
                dramatic_line(label+f"-reaction-{index+1}",line,begin,"Labor",east=index==0)
            seq=model.interaction_sequences[seq_id]
            shot=next(step for step in seq.steps if isinstance(step,ScreenOverlayStep))
            other=next(step for step in model.interaction_sequences[10 if seq_id==9 else 9].steps
                       if isinstance(step,ScreenOverlayStep))
            im=wait(label+"-original-finale",lambda im:shot_matches(im,shot)>.83
                    and shot_matches(im,shot,lower=True)>.83 and shot_matches(im,other)<.55,25)
            assert shot_matches(im,shot)>.83 and shot_matches(im,shot,lower=True)>.83
            print("Native original full-screen shot match (entire/lower field):",label,
                  round(shot_matches(im,shot),3),round(shot_matches(im,shot,lower=True),3),flush=True)
        assert process.wait(timeout=45)==0
        heard(label,"sequence:9:2" if identity=="PublishResearch" else "sequence:10:2",begin)
    saves=output/"saves";saves.mkdir(exist_ok=True)
    args=["scummvm","--subtitles","--no-aspect-ratio","--scale-factor=2",
          "--config="+str(saves.resolve()/"scummvm.ini"),"--savepath="+str(saves.resolve()),
          "--path="+str(data.resolve())]
    env={**os.environ,"SDL_AUDIODRIVER":"disk" if audio else "dummy"}
    if audio:env["SDL_DISKAUDIOFILE"]=str(audio.path.resolve())
    with (output/"scummvm.log").open("w") as log:
        process=subprocess.Popen([*args,"tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            office=wait("office",lambda im:room_is(im,"Office") and actor_match(im,"SpeakerAssistant"),75)
            time.sleep(2)
            undamaged(frame("office-painted"),"Office")
            room_music("Office",long=True)
            _walk_click(*at(88,136))
            wait("ida-original-hero",lambda im:hero_match(im,88,136),20)
            # Locked choice is hidden; once the original notebook is held it
            # becomes a visible direct answer without a movement command.
            choice(True,"office-locked-dialogue")
            pick("Notebook","notebook-owned")
            choice(False,"office-notebook-dialogue")
            if route=="photo":pick("Photo","photo-owned")
            passage("Door","Office","Archive","archive-entry")
            wait("archive-archivist",lambda im:actor_match(im,"SpeakerArchivist"))
            undamaged(frame("archive-painted"),"Archive")
            if route=="archive":
                pick("LabPass","archive-pass")
                passage("Door2","Archive","Cafe","cafe-pass-without-hint")
                passage("Door3","Cafe","Labor","pass-without-knowledge",False)
                passage("Back3","Cafe","Archive","archive-return-before-clue")
                use("Notebook","DoorLocalCompareArchive","missing-fragment")
                # The actual approach is (123,100) snapped to the closest
                # walkbox edge (123,125). Ida then covers 150 of the 360
                # changed image pixels. Prove the approach, wait for the
                # real interaction to finish, and move her out of the way
                # before requiring the full original image comparison.
                wait("comparison-refused-approach",lambda im:room_is(im,"Archive") and hero_match(im,123,125))
                clear_text("comparison-refused-dialogue","Archive")
                _walk_click(*at(160,136));park()
                wait("comparison-refused",lambda im:room_is(im,"Archive") and hero_match(im,160,136)
                     and object_match(im,"DoorLocalCompareArchive",1,changed=True))
                clear_text("comparison-refused-done","Archive")
                pick("ArchiveFragment","fragment-owned")
                grant_by_talk("SpeakerArchivist","ArchiveCard","archivist-card-grant")
                use("Notebook","DoorLocalCompareArchive","compare")
                wait("comparison-success-approach",lambda im:room_is(im,"Archive") and hero_match(im,123,125))
                clear_text("comparison-success-dialogue","Archive")
                _walk_click(*at(160,136));park()
                wait("compared",lambda im:room_is(im,"Archive") and hero_match(im,160,136)
                     and object_match(im,"DoorLocalCompareArchive",2,changed=True) and inventory_ok(im))
                clear_text("compared-done","Archive")
                speak("SpeakerArchivist","archivist-found-place")
                passage("Door2","Archive","Cafe","cafe-archive-clue")
            else:
                passage("Door2","Archive","Cafe","cafe-no-archive-clue")
                passage("Door3","Cafe","Labor","no-clue-no-pass",False)
                wait("cafe-witness",lambda im:actor_match(im,"SpeakerWitness"))
                undamaged(frame("cafe-painted"),"Cafe")
                greeting=speak("SpeakerWitness","witness-greeting")
                show("Notebook" if route=="notebook" else "Photo","SpeakerWitness","witness-"+route)
                passage("Door3","Cafe","Labor","clue-without-pass",False)
                grant_by_talk("SpeakerWitness","LabPass","witness-pass")
            passage("Door3","Cafe","Labor","labor-unlocked")
            brief_lab()
            if route=="archive":
                # One actual saved decision checkpoint proves the other end
                # is reachable from the same preserved native game state.
                baseline=clear_text("save-ready","Labor")
                open_native_global_menu();time.sleep(2)
                frame("save-menu")
                verify_global_menu_ready(output/"scummvm-save-menu.png")
                verify_save_menu_open(output/"scummvm-save-ready.png",output/"scummvm-save-menu.png")
                click((512,367),2);click((298,285),2)
                subprocess.run(["xdotool","type","--clearmodifiers","--delay","60","Professor Entscheidung"],check=True)
                click((618,414))
                slot=saves/"tentacle.s01"
                wait("checkpoint-saved",lambda im:slot.is_file() and slot.stat().st_size>0 and room_is(im,"Labor"))
                digest=sha256(slot.read_bytes()).hexdigest()
                finish("PublishResearch","publish-consequence")
                assert sha256(slot.read_bytes()).hexdigest()==digest
                if audio:
                    audio.path=output/"scummvm-audio-restored.pcm"
                    env["SDL_DISKAUDIOFILE"]=str(audio.path.resolve())
                process=subprocess.Popen([*args,"--save-slot=1","tentacle"],stdout=log,stderr=subprocess.STDOUT,env=env)
                wait("checkpoint-loaded",lambda im:room_is(im,"Labor") and inventory_ok(im),75)
                finish("ProtectResearch","restored-protect-consequence")
                endings=("publish","protect");save_restored=True
            else:
                ending="ProtectResearch" if route=="photo" else "PublishResearch"
                finish(ending,route+"-consequence")
                endings=(ending,);save_restored=False
        except BaseException:
            if process.poll() is None:frame("failure")
            raise
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=8)
    if audio:
        if route=="archive":
            assert all(f"room:{name}" in audio.evidence for name in rooms)
            assert audio.evidence["office_beyond_source_duration"]
        for recording in output.glob("scummvm-audio*.pcm"):
            recording.unlink()
    if feedback:
        assert "unbriefed-decision-blocked:blocked-hint" in player_feedback
        assert "one-briefing-blocked:blocked-hint" in player_feedback
        assert ("pass-without-knowledge:blocked-hint" if route=="archive" else "no-clue-no-pass:blocked-hint") in player_feedback
        if route!="archive":assert "clue-without-pass:blocked-hint" in player_feedback and f"witness-{route}:next-action" in player_feedback
    (output/"completed.json").write_text(json.dumps({"passed":True,"route":route,"endings":endings,
        "native_save_both_endings":save_restored,"original_hero":True,"both_lab_npcs":True,
        "retained_inventory":carried,"engine":"stock ScummVM",
        "audio":audio.evidence if audio else None,"player_feedback":player_feedback if feedback else None},indent=2))

if __name__=="__main__":play(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

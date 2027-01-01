"""Normal Studio authoring of the accepted illustrated Station 7 project."""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from zipfile import ZipFile
import json,re,sys,shutil
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import change_dialogue_line,change_item
from adventure_studio.studio_sequences import (compose_story_project,sequence_steps,
    append_selected_sequence_step,replace_sequence_step,author_object_feedback,
    save_room_cue,edit_room_cue_action,import_room_sound)
from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from adventure_studio.studio_room_ambience import prepare_room_ambience
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_HASH="3ab8354a322b209be23c8bc3ca0df70cc74ba86644ffe56d6778300c539545b7"
ROOMS=("Control","Service","Reactor","Airlock")
INTRO="Notfall! Der Funk ist tot. Station Sieben verliert ihre Umlaufbahn."
ACTORS={"Ego":"Spielfigur","SpeakerTechnician":"Technikerin","SpeakerRobot":"Wartungsroboter","SpeakerPilot":"Pilotin"}

def verify_voices(raw,reference):
    d=parse_document(raw);want=parse_document(reference)
    targets=voice_targets(raw);prior=voice_targets(reference)
    assert len(targets)==7 and all(t.sound_id for t in targets)
    assert [(t.id,t.role,t.room,t.text) for t in targets]==[(t.id,t.role,t.room,t.text) for t in prior]
    assert len({t.sound_id for t in targets})==7
    sounds={s.id:s for s in d.sound_assets}
    for t in targets:assert sounds[t.sound_id].room==t.room and len(sounds[t.sound_id].voc)>100
    for a,b in zip(d.interaction_sequences,want.interaction_sequences):
        assert replace(a,steps=b.steps)==b
        for g,w in zip(a.steps,b.steps,strict=True):
            if getattr(w,"text",None) and type(g)==type(w) and getattr(g,"sound_id",None)!=getattr(w,"sound_id",None):
                assert replace(g,sound_id=w.sound_id,native_mouth_ticks=w.native_mouth_ticks)==w
            else:assert g==w
    assert replace(d,interaction_sequences=want.interaction_sequences,sound_assets=want.sound_assets,
                   dialogue_voice_cues=want.dialogue_voice_cues)==want

def author(source,output,assets,stage="start"):
    output.mkdir(parents=True,exist_ok=True)
    if stage=="start":assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
    if stage=="story":assert sha256(source.read_bytes()).hexdigest()=="3dc42620a6261b12ea496bd8aa1145ffc80844bc509e1f46485725c36819ed58"
    if stage=="feedback":assert sha256(source.read_bytes()).hexdigest()=="341369d3cfbc84f2afd8db1493f019266ae64cee8249366f6c1bd92dc3d6542b"
    if stage=="voice":assert sha256(source.read_bytes()).hexdigest()=="dd6346f7af3fc32e38f3bee38747d9e98cb9e578a4f152ae96187210053baaea"
    if stage=="intro-delay":assert sha256(source.read_bytes()).hexdigest()=="ac730da8fc76c5e277c4dbfea94a21f0b13aac722516c005af7f2e1aab4cc9fa"
    if stage=="midi-entry":assert sha256(source.read_bytes()).hexdigest()=="d455bf1a7ae656ce671f418d08ba0da62b37431d867c8a2f2123f367d65bf19f"
    if stage=="pilot-position":assert sha256(source.read_bytes()).hexdigest()=="75bfc73046208e6d7615eea7420810f2c0568e54860369b77e7229d9f3a7475d"
    manifest=json.loads((assets/"story-authoring-manifest.json").read_text())
    pronunciations=json.loads((assets/"speech-pronunciation-de.json").read_text())
    models=json.loads((assets/"piper-models.json").read_text())["roles"]
    story,raw=parse_studio_project(source.read_text());original=parse_document(raw)
    assert original.ego_costume=="StationHero" and len(original.rooms)==4
    target=output/"notfall-station-7.studio.json";game=output/"notfall-station-7.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,value):
            f=field(id_);f.fill(str(value));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def choose_room(name):
            select(p,"native-room",name);expect(field("native-workspace-context")).to_have_value(name)
        def confirm(name):
            p.get_by_role("button",name=name,exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU"))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN"))
        def checkpoint(name,expected_story,expected):
            path=output/name;download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            actual=parse_document(rr);wanted=parse_document(compose_story_project(ss,expected))
            if ss!=expected_story or actual!=wanted:
                print("Checkpoint mismatch: story equal",ss==expected_story,flush=True)
                print("Differing native fields:",[k for k in actual.__dataclass_fields__ if getattr(actual,k)!=getattr(wanted,k)],flush=True)
                print("Actual Control cues:",[c for c in actual.room_cues if c.room=="Control"],flush=True)
                print("Expected Control cues:",[c for c in wanted.room_cues if c.room=="Control"],flush=True)
                raise AssertionError("Saved ordinary Studio project differs from expected author edit")
            print("Actual Studio checkpoint:",name,flush=True)
            return path,rr
        def native_tab():select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(source)
            if stage not in ("voice","intro-delay","midi-entry","pilot-position"):
                if stage=="start":
                    select_studio_tab(p,"Dialogzeilen")
                    for row in manifest["nodes"]:
                        select(p,"story-dialogue-line-select",row["label"])
                        box=p.get_by_role("textbox",name="Sprechtext",exact=True)
                        expect(box).to_have_value(row["old"]);box.fill(row["text"])
                        confirm("Dialogänderung prüfen")
                        story=change_dialogue_line(story,row["id"],row["text"],row["speaker"]).story_json
                        print("Story node:",row["id"],flush=True)
                    select_studio_tab(p,"Gegenstände")
                    for row in manifest["items"]:
                        select(p,"story-item-select",row["label"])
                        box=p.get_by_role("textbox",name="Beschreibung",exact=True).first
                        name=p.get_by_role("textbox",name="Name",exact=True).first
                        expect(box).to_have_value(row["old"]);expect(name).to_have_value(row["old_name"])
                        name.fill(row["name"]);box.fill(row["text"])
                        confirm("Gegenstandsänderung prüfen")
                        story=change_item(story,row["id"],row["name"],row["text"]).story_json
                        print("Story item:",row["id"],flush=True)
                    raw=compose_story_project(story,raw)
                    assert parse_document(raw).actors==original.actors and parse_document(raw).costumes==original.costumes
                    path,raw=checkpoint("station-story-authoring.studio.json",story,raw)
                    open_project(path);native_tab()
                else:
                    native_tab()
                    print("Continuing exact ordinary Studio checkpoint:",stage,flush=True)
                if stage in ("start","story"):
                    for row in manifest["steps"]:
                        identity=row["identity"];room=identity.split("|")[0]
                        choose_room(room);select(p,"native-condition-sequence",row["label"])
                        append=row.get("append",False)
                        actor=None if row["speaker"]=="Ego" else row["speaker"]
                        if not append:
                            n=row["step"]
                            select(p,"native-action-step-pick",f"{n+1}. {sequence_steps(raw,identity)[n]}")
                            expect(field("native-action-step-selection")).to_have_value(re.compile(rf" / Schritt {n+1}$"))
                            expect(field("native-action-subtitle")).to_have_value(row["old"])
                        expect(field("native-action-steps")).to_have_value(re.compile(re.escape(sequence_steps(raw,identity)[0])))
                        select(p,"native-action-kind","Gesprochene Zeile")
                        expect(p.get_by_role("radio",name="Fest, zentriert",exact=True)).to_be_visible()
                        select(p,"native-action-actor",ACTORS[row["speaker"]])
                        fill("native-action-subtitle",row["text"])
                        p.get_by_role("radio",name="Fest, zentriert",exact=True).check()
                        for id_,v in (("x",160),("y",18),("right",304)):fill("native-speech-"+id_,v)
                        click("native-action-add-selected" if append else "native-action-replace")
                        expect(field("native-project-report")).to_have_value("Interaktionsablauf geändert und validiert")
                        if append:
                            raw=append_selected_sequence_step(raw,identity,"Gesprochene Zeile",actor,None,None,None,
                                160,18,"center",row["text"],text_right=304)
                        else:
                            raw=replace_sequence_step(raw,identity,n,"Gesprochene Zeile",actor,None,None,None,
                                160,18,"center",row["text"],text_right=304)
                        expect(field("native-action-steps")).to_have_value(re.compile(re.escape(row["text"])))
                        print("Native readable spoken step:",identity,flush=True)
                    path,raw=checkpoint("station-spoken-authoring.studio.json",story,raw)
                    open_project(path);native_tab()
                    p.get_by_text("Rückmeldungen zu diesem Gegenstand",exact=True).click()
                    for row in manifest["feedback"]:
                        choose_room(row["room"]);select(p,"native-hotspot",row["object"])
                        # Non-pickable controls correctly disable the pickup
                        # field. Edit only applicable feedback, not disabled text.
                        take=field("object-pickup-text");miss=field("object-use-miss-text")
                        expect(take).to_be_visible();expect(miss).to_be_visible()
                        if row["pickup"] is not None:
                            expect(take).to_be_editable();fill("object-pickup-text",row["pickup"])
                        else:
                            expect(take).to_have_value("")
                        if row["miss"] is not None:
                            expect(miss).to_be_editable();fill("object-use-miss-text",row["miss"])
                        else:
                            expect(miss).to_have_value("")
                        click("object-feedback-save")
                        expect(field("native-project-report")).to_have_value(re.compile("^Objektrückmeldungen gespeichert"))
                        raw=author_object_feedback(raw,row["room"],row["object"],row["pickup"],row["miss"])
                        print("Actual feedback:",row["object"],flush=True)
                    path,raw=checkpoint("station-feedback-authoring.studio.json",story,raw)
                    open_project(path);native_tab()
                # The emergency notice remains relevant until the alarm is
                # activated. On returning after that, it must not repeat.
                # This reuses the actual already-authored Alarm story state.
                choose_room("Control")
                p.locator("#room-cue-editor").get_by_role("button",name="Neuer Ablauf",exact=True).click()
                expect(field("room-cue-select")).to_have_value("")
                fill("room-cue-name","Notfallmeldung")
                p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten").check()
                click("room-cue-save");expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
                expect(field("room-cue-select")).to_have_value("Notfallmeldung")
                raw,cue=save_room_cue(raw,"Control",None,"Notfallmeldung",start_on_entry=True,scope="room")
                select(p,"room-cue-action",CONTINUE_CUE_KIND);select(p,"room-cue-target","Alarm")
                select(p,"room-cue-comparison","gleich");fill("room-cue-value",0);click("room-cue-add")
                expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 1 Schritt.")
                raw=edit_room_cue_action(raw,"Control",cue,"steps","append",kind=CONTINUE_CUE_KIND,target_id="var:Alarm",amount=0)
                select(p,"room-cue-action",ROOM_NOTICE_KIND);fill("room-cue-color",INTRO);click("room-cue-add")
                expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 2 Schritte.")
                raw=edit_room_cue_action(raw,"Control",cue,"steps","append",kind=ROOM_NOTICE_KIND,subtitle=INTRO)
                path,raw=checkpoint("station-narrative-authoring.studio.json",story,raw)
                open_project(path);native_tab()
                unvoiced=raw
                panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
                for role_label,role in role_choices(unvoiced):
                    plan=role_plan(unvoiced,role);assert plan and role in models
                    select(p,"studio-voice-role",role_label);select(p,"studio-voice-model",models[role]+".onnx")
                    click("studio-voice-load")
                    expect(p.locator("#studio-voice-plan-status")).to_contain_text(f"{len(plan)} Zeilen geladen.")
                    for i,row in enumerate(plan,1):
                        _,room,subtitle,_=row;spoken=pronunciations.get(subtitle)
                        if not spoken:continue
                        select(p,"studio-voice-line",f"{i}. {room}: {subtitle}")
                        expect(field("studio-voice-spoken")).to_have_value(subtitle)
                        fill("studio-voice-spoken",spoken);click("studio-voice-correct")
                        expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                    click("studio-voice-prepare")
                    expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
                    waveform=p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")
                    expect(waveform).to_be_visible();expect(waveform.locator("audio[src]")).to_have_attribute("src",re.compile("^blob:"))
                    expect(waveform.locator("button.play-pause-button")).to_be_enabled()
                    panel.screenshot(path=str(output/f"stimme-{role}.png"))
                    click("studio-voice-adopt")
                    expect(p.locator("#studio-voice-status")).to_contain_text(f"{len(plan)} Sprachzeilen gespeichert.")
                    print("Completed role:",role,len(plan),flush=True)
                path=output/"station-voice-authoring.studio.json"
                download(p,"studio-project-save","studio-project-download",path)
                ss,raw=parse_studio_project(path.read_text());assert ss==story
                verify_voices(raw,unvoiced)
                print("Actual Studio checkpoint: station-voice-authoring.studio.json",flush=True)
                open_project(path);native_tab()
            else:
                native_tab()
                assert len(voice_targets(raw))==7 and all(t.sound_id for t in voice_targets(raw))
            if stage=="pilot-position":
                # In the actual game the pilot stood over the return portal,
                # which caught the Talk click. Place the original actor at
                # her own existing talk hotspot away from the door and hero.
                from adventure_studio.studio_actors import move_actor
                choose_room("Airlock")
                select(p,"native-placement-actor","SpeakerPilot")
                expect(field("native-placement-room")).to_have_value("Airlock")
                expect(field("native-placement-x")).to_have_value("104")
                expect(field("native-placement-y")).to_have_value("132")
                fill("native-placement-x",194)
                click("native-placement-save")
                expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
                raw=move_actor(raw,"SpeakerPilot","Airlock",194,132,"E")
                print("Pilot placed at her own talk target, clear of the return portal.",flush=True)
            elif stage=="midi-entry":
                # Real native capture showed two overlapping scores:
                # the airlock VOC and the old automatically started MIDI.
                # Retain the latter as an assigned, explicitly cued scene score.
                from adventure_studio.studio_sequences import set_room_music_entry
                from adventure_studio.scumm_assets import scummc_room_source
                choose_room("Airlock")
                before=parse_document(raw)
                room=next(r for r in before.rooms if r.name=="Airlock")
                assert room.music_id=="EvacuationTheme" and room.music_start_on_entry
                assert "startMusic(EvacuationTheme);" in scummc_room_source(room)
                click("native-midi-entry-manual")
                expect(field("native-project-report")).to_have_value("MIDI für Airlock startet nur durch Abläufe.")
                raw=set_room_music_entry(raw,"Airlock",False)
                after=parse_document(raw)
                changed=next(r for r in after.rooms if r.name=="Airlock")
                assert changed==replace(room,music_start_on_entry=False)
                assert replace(after,rooms=before.rooms)==before
                assert "startMusic(EvacuationTheme);" not in scummc_room_source(changed)
                assert 'sound EvacuationTheme = "EvacuationTheme.soun";' in scummc_room_source(changed)
                print("Airlock MIDI remains assigned for scene cues but no longer starts on room entry.",flush=True)
            elif stage=="intro-delay":
                # Real native playback showed the initial text was absent.
                # Give room entry / palette / music startup time to settle.
                choose_room("Control");select(p,"room-cue-select","Notfallmeldung")
                cue=next(c.id for c in parse_document(raw).room_cues if c.room=="Control" and c.label=="Notfallmeldung")
                picker=field("room-cue-step");picker.click()
                p.locator("#room-cue-step").get_by_role("option",name=re.compile(r"^2\. ")).click()
                expect(field("room-cue-action")).to_have_value(ROOM_NOTICE_KIND)
                expect(field("room-cue-color")).to_have_value(INTRO)
                select(p,"room-cue-action","Warten")
                expect(p.locator("#room-cue-value")).to_contain_text("Sekunden")
                fill("room-cue-value",2);click("room-cue-replace")
                expect(picker).to_have_value(re.compile(r"^2\. .*2"))
                raw=edit_room_cue_action(raw,"Control",cue,"steps","replace",position=1,kind="Warten",amount=2)
                select(p,"room-cue-action",ROOM_NOTICE_KIND);fill("room-cue-color",INTRO);click("room-cue-add")
                expect(field("room-cue-status")).to_have_value("Aktionen gespeichert: 3 Schritte.")
                raw=edit_room_cue_action(raw,"Control",cue,"steps","append",kind=ROOM_NOTICE_KIND,subtitle=INTRO)
                picker.click()
                p.locator("#room-cue-step").get_by_role("option",name=re.compile(r"^3\. ")).click()
                expect(field("room-cue-action")).to_have_value(ROOM_NOTICE_KIND)
                expect(field("room-cue-color")).to_have_value(INTRO)
                print("Opening emergency briefing delayed after actual room startup.",flush=True)
            else:
                panel=p.locator("#room-ambience");panel.locator("button").first.press("Enter")
                for room in ROOMS:
                    choose_room(room);sid=room+"Originalmusik";file=assets/f"{room}-Originalmusik.voc"
                    wrapper=p.locator("#native-voc-file");clear=wrapper.get_by_role("button",name="Clear",exact=True)
                    if clear.is_visible():clear.click()
                    wrapper.locator("input[type=file]").set_input_files(str(file));expect(wrapper).to_contain_text(file.name)
                    fill("native-voc-id",sid)
                    p.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
                    expect(field("native-project-report")).to_have_value(f"VOC {sid} für {room} gespeichert; ScummC erstellt die native SOUN-Ressource beim Export")
                    raw=import_room_sound(raw,room,sid,str(file))
                    click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
                    select(p,"room-ambience-source",f"{room}: {sid}")
                    target_picker=panel.locator("#room-ambience-targets")
                    target_picker.get_by_role("combobox").click();target_picker.get_by_role("option",name=room,exact=True).click()
                    fill("room-ambience-suffix","Originalmusik");fill("room-ambience-name","Originalmusik")
                    pause=room=="Airlock"
                    p.locator("#room-ambience-pause-scene input[type=checkbox]").set_checked(pause)
                    expected=prepare_room_ambience(raw,room+"|"+sid,(room,),"Originalmusik","Originalmusik",False,pause_during_scene=pause)
                    click("room-ambience-review")
                    expect(field("room-ambience-summary")).to_have_value("\n".join(expected.descriptions)+"\nNoch nicht übernommen.")
                    expect(panel.get_by_test_id("waveform-Vorhandener Originalton")).to_be_visible()
                    panel.screenshot(path=str(output/f"musik-{room}.png"))
                    click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
                    raw=expected.project
                    print("Completed room music:",room,"scene pause",pause,flush=True)
                    if room!=ROOMS[-1]:
                        path,raw=checkpoint(f"station-music-{room}-authoring.studio.json",story,raw)
                        open_project(path);native_tab()
                        panel=p.locator("#room-ambience");panel.locator("button").first.press("Enter")
            path,final_raw=checkpoint("station-final-authoring.studio.json",story,raw)
            shutil.copyfile(path,target)
            path=target
            final=parse_document(final_raw)
            assert all(t.sound_id for t in voice_targets(final_raw))
            assert final.costumes==original.costumes
            assert final.actors==tuple(replace(a,x=194) if stage=="pilot-position" and a.id=="SpeakerPilot" else a for a in original.actors)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(path,430);native_tab()
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==final
            print("Actual mobile and desktop Station audio/story exports are identical.",flush=True)
        except Exception:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else "start")

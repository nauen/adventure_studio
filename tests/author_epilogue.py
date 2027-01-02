"""Extend the already staged Sternzeichen ending into a real original epilogue."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document, VoiceLineStep, EndGameStep
from adventure_studio.studio_service import append_story_chapter,add_connected_scene,add_room_item,change_puzzle
from adventure_studio.studio_sequences import compose_story_project,author_room_walkbox,author_room_camera_plan,author_story_subtitles,author_exit_position,promote_story_finale,stage_story_reward,sequence_choices,sequence_steps,story_reward_staging_choices
from adventure_studio.studio_scene_block import build_staging_step,prepare_scene_block,EGO_SPEAKER
from adventure_studio.studio_role_voices import voice_targets,role_plan
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_scene_asset import bind_scene_image
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import bind_object_images
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_lighthouse import click_image_pixel,visible_preview,await_walkbox_selection
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
SOURCE_SHA='e9d2420ef91e0967c683fa1a89844ceb94c568055be320847ddb4cd60334c257'
R,S,D='RelayRoom','SignalRoom','DawnArchive'
KEY,GATE,GOAL='VermaechtnisEvidence','DoorRouteVermaechtnisEntrance','DoorLocalVermaechtnisGoal'
ARGS=(R,'Vermaechtnis','Vaters Vermächtnis','Die Rettung gelingt. Im Funkpult entdeckt Mara Vaters Archivschlüssel. Ein letzter Gang führt ins Morgenarchiv und zu Vaters Sternbuch.',D,'Morgenarchiv','Ein altes Sternarchiv im Morgenlicht. Links führt ein Gang zurück. Auf dem Schreibtisch liegt Vaters verschlossenes Sternbuch.','Archivschlüssel','Ein messingner Schlüssel mit Sternzeichen. Er öffnet den Archivgang hinter dem Maschinenraum und das alte Sternbuch.','Archivgang','Die verschlossene Holztür hat ein sternförmiges Schlüsselloch. Dahinter liegt Vaters Morgenarchiv.','Vaters Sternbuch','Vaters handschriftliches Sternbuch ist mit demselben Sternschluss verschlossen.','Vaters Sternbuch ist offen. Seine Beobachtungen sind gerettet.')
OBJECTS=[(S,KEY,(248,80,24,16),False,('archive-key.png',),True,(260,132),None),
 (R,GATE,(448,8,40,104),False,('gate-closed.png','gate-open.png'),False,(468,132),(48,132)),
 (D,'BackRouteVermaechtnisEntrance',(0,24,48,104),True,(),False,(24,132),(468,132)),
 (D,GOAL,(168,72,64,24),True,('book-open.png',),False,(200,132),None)]
HINT='Im Funkpult liegt Vaters Archivschluessel. Der Archivgang ist hinter dem Maschinenraum.'
LAST='Vater, du hast die Sterne beobachtet, um den Menschen den Weg zu zeigen.'
OLD_STAGE='SignalRoom|DoorLocalTallichtGoal|Use|item:Kuppel::TallichtEvidence'
FINAL_STAGE='DawnArchive|DoorLocalVermaechtnisGoal|Use'
def origin(data):return 'Original ImageGen / Vermaechtnis / PNG SHA256 '+', '.join(sha256(d).hexdigest() for d in data)

def author(source,assets,out,resume=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old= parse_document(raw)
    old_story=parse_story_document(story)
    old_targets={(t.room,t.text,t.sound_id) for t in voice_targets(raw)}
    previous_finale=next(x for x in old.interaction_sequences if x.story_finale)
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);p=None;current=None;path=source
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def accordion(id_,control):
            if not p.locator("#"+control).is_visible():p.locator("#"+id_+" button").first.press("Enter")
        def open_project(path,width=1440):
            nonlocal p,current
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            current=None
        def room(name):
            nonlocal current
            if current!=name:select(p,"native-room",name);current=name
            expect(field("native-workspace-context")).to_have_value(name)
        def confirm(expected):
            nonlocal story
            expect(field("story-change-report")).to_have_value(re.compile("VORSCHAU"))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("ÜBERNOMMEN"))
            story=expected
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story,(name,"Story")
            assert path.read_text()==canonical_studio_project(story,raw),(name,"Native")
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def background(name,file):
            nonlocal raw,story
            room(name);data=(assets/file).read_bytes()
            accordion("scene-artwork","scene-artwork-load");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(name)
            p.locator("#scene-artwork-source input[type=file]").set_input_files(str(assets/file))
            accordion("scene-image-brief","scene-image-bind")
            p.locator("#scene-image-bind input[type=checkbox]").check()
            source_origin=origin((data,))
            fill("scene-image-origin",source_origin);fill("scene-artwork-height",144)
            wanted=prepare_scene_artwork(raw,name,data,144,(),True).project
            bound=bind_scene_image(story,wanted,name,data,source_origin)
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
            p.locator("#scene-artwork-preview").screenshot(path=str(out/f"{name}-native-vorschau.png"))
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            raw,story=wanted,bound
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            corners=f"10,125; {width-11},125; {width-11},141; 10,141"
            fill("native-walkbox-index",1);await_walkbox_selection(p,name,1)
            fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile("Walkbox 1 für "+name+" gespeichert"))
            raw=author_room_walkbox(raw,name,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(name)
            fill("native-camera-ego-x",48);fill("native-camera-ego-y",132);fill("native-camera-cues","follow_ego")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,name,48,132,"follow_ego",True)
            accordion("room-story-subtitles","room-story-subtitle-save")
            select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,name,SpeechPlacement.from_form(160,18,"center",304))
        def object_art(name,obj,box,base,files,crop,point,arrival):
            nonlocal raw,story
            room(name);select(p,"native-hotspot",obj)
            accordion("full-object-art","full-object-art-load");click("full-object-art-load")
            expect(field("full-object-art-context")).to_have_value(f"{name} / {obj}")
            for axis,v in zip(("x","y","width","height"),box):fill("full-object-art-"+axis,v)
            p.locator("#full-object-art-base input").set_checked(base)
            data=tuple((assets/file).read_bytes() for file in files)
            want=prepare_full_object_artwork(raw,name,obj,*box,base,data,crop,"",0).project
            if files:
                p.locator("#full-object-art-files input[type=file]").set_input_files([str(assets/file) for file in files])
                accordion("object-image-brief","object-image-crop")
                p.locator("#object-image-crop input[type=checkbox]").set_checked(crop)
                p.locator("#object-image-bind input[type=checkbox]").check()
                source_origin=origin(data)
                fill("object-image-origin",source_origin)
                new=bind_object_images(story,want,name,obj,data,source_origin)
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+len(files)} Bildzustände auf gemeinsamer Fläche geprüft"))
            p.locator("#full-object-art-preview").screenshot(path=str(out/f"{obj}-native-vorschau.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            raw=want
            if files:story=new
            select(p,"native-hotspot",obj);select(p,"native-object-walk-image","Bild 1")
            view=visible_preview(p,"native-object-walk-preview")
            width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            p.wait_for_function("(width) => document.querySelector('#native-object-walk-preview img')?.naturalWidth === width",arg=width)
            click_image_pixel(p,view,*point)
            expect(field("native-object-walk-point")).to_have_value(f"Bild 1: {point[0]}, {point[1]}")
            raw=set_object_image_walk_point(raw,name,obj,1,point)
            if arrival:
                click("native-position-reload")
                expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {name} / {obj}:"))
                for id_,v in (("native-exit-x",box[0]),("native-exit-y",box[1]),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(id_,v)
                click("native-exit-save");expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
                raw=author_exit_position(raw,name,obj,*box[:2],arrival_position=arrival)
        def ambience(source,target):
            nonlocal raw
            accordion("room-ambience","room-ambience-load")
            click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source",source.replace("|",": "))
            picker=p.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=target,exact=True).click()
            fill("room-ambience-suffix","Score");fill("room-ambience-name","Morgenarchiv beim Betreten")
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{target}: {target}Score"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,source,[target],"Score","Morgenarchiv beim Betreten",False).project
        def spoken_block(identity,text,position):
            nonlocal raw
            accordion("studio-scene-block","scene-block-load");click("scene-block-load")
            label=next(l for l,k in sequence_choices(raw) if k==identity)
            expect(field("scene-block-loaded")).to_have_value(label)
            steps=sequence_steps(raw,identity)
            select(p,"scene-block-position","Am Ende" if position==len(steps) else f"{position+1}. {steps[position]}")
            select(p,"scene-block-kind","Gesprochene Zeile")
            select(p,"scene-block-actor","Spielfigur (Ego – Sprechzeile)")
            fill("scene-block-subtitle",text);click("scene-block-add")
            expect(field("scene-block-list")).to_have_value(re.compile(re.escape(text)))
            click("scene-block-review");expect(field("scene-block-status")).to_have_value("1 Regieschritte geprüft. Noch nicht eingefügt.")
            click("scene-block-adopt");expect(field("scene-block-status")).to_have_value(re.compile("Regieblock eingefügt"))
            r=next(r for r in parse_document(raw).rooms if r.name==identity.split("|")[0])
            step=build_staging_step("Gesprochene Zeile",EGO_SPEAKER,None,None,None,None,subtitle=text,speech_placement=r.story_subtitles)
            raw=prepare_scene_block(raw,identity,position,(step,)).candidate
        try:
            if resume is None:
                open_project(source);select_studio_tab(p,"Szenen");select(p,"story-scene-select","Maschinenraum")
                accordion("story-chapter-continuation","story-chapter-preview")
                expect(field("story-chapter-previous")).to_have_value(re.compile("TallichtGoal"))
                for id_,value in zip(("id","title","synopsis","scene-id","scene-title","scene-description",
                    "evidence","evidence-description","entrance","entrance-description","goal","goal-description","goal-text"),ARGS[1:]):
                    fill("story-chapter-"+id_,value)
                click("story-chapter-preview")
                expect(field("story-change-report")).to_have_value(re.compile(r"VORSCHAU[\s\S]*Die bisherige Schlussregie bleibt erhalten"))
                p.locator("#story-change-report").screenshot(path=str(out/"vorschau-regie-erhalten.png"))
                download(p,"studio-project-save","studio-project-download",out/"not-applied.studio.json")
                assert (out/"not-applied.studio.json").read_bytes()==source.read_bytes()
                extended=append_story_chapter(story,*ARGS).story_json
                confirm(extended)
                select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
                expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
                raw=compose_story_project(story,raw)
                transferred=next(seq for seq in parse_document(raw).interaction_sequences if seq.hotspot_id=="DoorLocalTallichtGoal")
                assert transferred.steps==previous_finale.steps[:-1] and not transferred.story_finale
                assert transferred.use_item_id=="Kuppel::TallichtEvidence"
                save("01-kapitel-mit-erhaltener-regie")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");background(D,"dawn-archive.png");save("02-morgenarchiv")
                for i,args in enumerate(OBJECTS):
                    open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");object_art(*args);save(f"03-objekt-{i}")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe");room(D);ambience("ChartArchive|ChartArchiveScore",D);save("04-morgenarchiv-ton")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
                accordion("native-reward-staging","native-reward-stage-start")
                info=next(l for l,k in story_reward_staging_choices(raw) if k==OLD_STAGE)
                select(p,"native-reward-stage",info.split(" – ",1)[0])
                expect(field("native-reward-stage-info")).to_have_value(info)
                assert "Archivschlussel" in info
                click("native-reward-stage-start")
                expect(field("native-project-report")).to_have_value("Belohnungsregie geladen. Inventarbedingung und Übergabe bleiben erhalten.")
                raw,identity=stage_story_reward(raw,OLD_STAGE,"");assert identity==OLD_STAGE
                spoken_block(OLD_STAGE,HINT,len(sequence_steps(raw,OLD_STAGE)));save("05-rettung-und-archivhinweis")
                open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
                click("native-finale-promote")
                expect(field("native-project-report")).to_have_value("Story-Spielende als Schlussregie übernommen. Spielende bleibt letzter Schritt.")
                raw=promote_story_finale(raw)
                spoken_block(FINAL_STAGE,LAST,0);save("06-neues-spielende")
            else:
                assert sha256(resume.read_bytes()).hexdigest()=="c523673e6f6e245fd367a49aa324a44a96c7dc74a5cf92bb2499872d3145c802"
                path=resume
                story,raw=parse_studio_project(path.read_text())
                assert path.read_text()==canonical_studio_project(story,raw)
                transferred=next(seq for seq in parse_document(raw).interaction_sequences if seq.hotspot_id=="DoorLocalTallichtGoal")
                assert transferred.steps[:len(previous_finale.steps)-1]==previous_finale.steps[:-1] and not transferred.story_finale
                assert len(parse_story_document(story).chapters)==3 and len(parse_document(raw).rooms)==8
                print("Resuming exact previously browser-authored checkpoint:",sha256(path.read_bytes()).hexdigest(),flush=True)
            staged=parse_document(raw)
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
            accordion("studio-role-voice","studio-voice-load")
            plan=role_plan(raw,"Ego");assert {row[2] for row in plan}=={HINT,LAST},plan
            select(p,"studio-voice-role","Spielfigur (Ego)");select(p,"studio-voice-model","de_DE-ramona-low.onnx")
            click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("2 Zeilen geladen.")
            # Correct German pronunciation without changing the native subtitle.
            for j,(_,name,subtitle,_) in enumerate(plan,1):
                spoken=subtitle.replace("Archivschluessel","Archivschlüssel")
                if spoken!=subtitle:
                    select(p,"studio-voice-line",f"{j}. {name}: {subtitle}")
                    expect(field("studio-voice-spoken")).to_have_value(subtitle)
                    fill("studio-voice-spoken",spoken);click("studio-voice-correct")
                    expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
                    expect(field("studio-voice-spoken")).to_have_value(spoken)
                    p.locator("#studio-voice-plan").screenshot(path=str(out/"aussprache-korrigiert.png"))
            click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("2 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
            expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen").locator("button.play-pause-button")).to_be_enabled()
            click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("2 Sprachzeilen gespeichert.")
            final=out/"das-letzte-sternzeichen.studio.json";download(p,"studio-project-save","studio-project-download",final)
            ss,n=parse_studio_project(final.read_text());new=parse_document(n);assert ss==story
            voiced={(t.room,t.text,t.sound_id) for t in voice_targets(n)}
            assert old_targets<=voiced and len(voiced)==len(old_targets)+2 and all(t.sound_id for t in voice_targets(n))
            assert all(a in new.sound_assets for a in old.sound_assets)
            assert all(a in new.actors for a in old.actors) and all(c in new.costumes for c in old.costumes)
            assert new.dialogue_animation_cues==old.dialogue_animation_cues and new.dialogue_voice_cues==old.dialogue_voice_cues
            stripped=tuple(replace(seq,steps=tuple(replace(x,sound_id=None,native_mouth_ticks=None) if isinstance(x,VoiceLineStep) and x.text in (HINT,LAST) else x for x in seq.steps)) for seq in new.interaction_sequences)
            assert replace(new,sound_assets=staged.sound_assets,interaction_sequences=stripped)==staged
            kept=next(seq for seq in new.interaction_sequences if seq.hotspot_id=="DoorLocalTallichtGoal")
            assert kept.steps[:len(previous_finale.steps)-1]==previous_finale.steps[:-1] and not kept.story_finale
            for r in old.rooms:
                current=next(x for x in new.rooms if x.name==r.name)
                assert r.pixels==current.pixels and r.palette==current.palette[:len(r.palette)]
                assert all(h in current.hotspots for h in r.hotspots)
            assert len(parse_story_document(ss).chapters)==3 and len(new.rooms)==8
            game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430);select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"studio-project-save","studio-project-download",out/"mobil.studio.json")
            assert (out/"mobil.studio.json").read_bytes()==final.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            report={"passed":True,"source_sha256":SOURCE_SHA,"project_sha256":sha256(final.read_bytes()).hexdigest(),
                    "game_sha256":sha256(game.read_bytes()).hexdigest(),"chapters":3,"rooms":8,
                    "previous_authored_staging_preserved":True,"desktop_mobile_zip_equal":True,"two_new_voiced_lines":True}
            (out/"epilogue-evidence.json").write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:
                try:p.screenshot(path=str(out/"browser-failure.png"),timeout=5000)
                except Exception:pass
            raise
        finally:browser.close()
if __name__=="__main__":author(*(Path(x) for x in sys.argv[1:]))

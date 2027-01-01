"""Illustrate the exact accepted Station 7 ST06 project in ordinary Studio.

Reference computations only compare the editor's saved files; no project is
manufactured by this script. Actor bindings and the prior 496/472, 2/4 cut stay.
"""
from pathlib import Path
from dataclasses import replace
import json, os, re, sys
from zipfile import ZipFile
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document, canonical_json
from adventure_studio.studio_service import change_position,item_position
from adventure_studio.studio_sequences import (compose_story_project,author_room_camera_plan,
    room_camera_form_values,author_room_walkbox,author_story_subtitles,author_exit_position,
    author_hotspot_position,import_room_zplane,replace_sequence_step,sequence_step_fields,
    sequence_choices,sequence_steps,save_room_cue,edit_room_cue_action)
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_actors import move_actor
from adventure_studio.studio_shared_artwork import ArtSource,prepare_shared_artwork
from adventure_studio.studio_hero_sheet import prepare_hero_sheet
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.scumm_verb_presentation import GERMAN_CLASSIC_ACTION_NAMES
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection, visible_preview, click_image_pixel
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point

ART=Path(__file__).resolve().parents[1]/"examples/station_chapter"
SOURCES=ART/"source-art"; OBJECTS=ART/"authoring-art"
M=json.loads((ART/"station-visual-manifest.json").read_text())
LABELS=tuple((verb,GERMAN_CLASSIC_ACTION_NAMES[verb]) for verb in
             ("Give","PickUp","Use","Open","LookAt","Push","Close","TalkTo","Pull","WalkTo"))
INK=((7,"#f6dab4"),(15,"#d4eadb"),(0,"#2b251e"),(6,"#f6dab4"),(11,"#ffe2a6"))
POSITION=SpeechPlacement(160,18,"center",304)

def author(source,output,resume=False):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    old_story=story
    scenes={s.id:s.title for s in parse_story_document(story).scenes}
    items={i.id:i.name for i in parse_story_document(story).items}
    saved=output/"notfall-station-7.studio.json"
    desktop=output/"notfall-station-7.zip"
    mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def accordion(id_):p.locator("#"+id_).locator("button").first.press("Enter")
        def upload(id_,paths):
            paths=[paths] if isinstance(paths,Path) else paths
            wrapper=p.locator("#"+id_)
            clear=wrapper.get_by_role("button",name="Clear",exact=True)
            if clear.is_visible():clear.click()
            wrapper.locator("input[type=file]").set_input_files([str(path) for path in paths])
            if len(paths)>1:
                # The multi-file table inserts whitespace into the visible
                # filename but exposes the exact name as the cell label.
                rows=wrapper.get_by_role("row")
                expect(rows).to_have_count(len(paths))
                for i,path in enumerate(paths):
                    expect(rows.nth(i).get_by_role("cell",name=path.name,exact=True)).to_be_visible()
            else:
                expect(wrapper).to_contain_text(re.compile(re.escape(paths[0].stem)+r"\s*"+re.escape(paths[0].suffix)))
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        def room(name):
            select(p,"native-room",name)
            expect(field("native-workspace-context")).to_have_value(name)
        def state_report(s):
            expect(field("native-project-report")).to_have_value(s)
        def checkpoint(name):
            path=output/name
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story
            assert parse_document(rr)==parse_document(compose_story_project(story,raw))
            print("Actual Studio checkpoint:",name,flush=True)
            return path
        try:
            open_project(source)
            if resume:
                select_studio_tab(p,"Native Interaktionsabläufe")
                print("Continuing exact prior ordinary Story, paintings and navigation checkpoint",flush=True)
            else:
                select_studio_tab(p,"Szenen")
                placements=[(r,obj,x,y) for r,obj,x,y,*_ in M["pickups"]]+[
                    (r,obj,min(x,304),y) for r,obj,x,y,*_ in M["states"] if obj in items]
                for r,obj,x,y in placements:
                    select(p,"story-scene-select",scenes[r])
                    select(p,"story-position-item",items[obj])
                    oldx,oldy=item_position(story,obj)
                    expect(field("story-position-context")).to_have_value(f"{obj}: {oldx},{oldy}")
                    click("story-position-reload")
                    expect(field("story-position-context")).to_have_value(f"Entwurf geladen – {obj}: {oldx},{oldy}")
                    fill("story-position-x",x);fill("story-position-y",y)
                    click("story-position-save")
                    expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU"))
                    p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
                    expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN"))
                    story=change_position(story,obj,x,y).story_json
                    print("Story placement",obj,x,y,flush=True)
                raw=compose_story_project(story,raw)
                assert parse_document(raw).interaction_sequences==original.interaction_sequences
                assert parse_document(raw).actors==original.actors
                story_saved=checkpoint("station-story-authoring.studio.json")
                open_project(story_saved)
                select_studio_tab(p,"Projektübersicht")
                panel=p.locator("#studio-classic-actions");panel.locator("button").first.press("Enter")
                panel.get_by_role("button",name="Gespeicherte Beschriftungen laden").click()
                expect(field("studio-classic-status")).to_have_value("Gespeicherte Beschriftungen geladen.")
                panel.get_by_role("button",name="Deutsche Kurzbeschriftungen").click()
                expect(field("studio-classic-status")).to_have_value("Vorlage geladen. Noch nicht gespeichert.")
                panel.get_by_role("button",name="Startbeschriftungen übernehmen").click()
                expect(field("studio-classic-status")).to_have_value("Startbeschriftungen gespeichert.")
                raw=canonical_json(replace(parse_document(raw),classic_action_labels=LABELS))
                select_studio_tab(p,"Native Interaktionsabläufe")
                accordion("native-shared-art");captions=[]
                for name,settings in M["rooms"].items():
                    room(name)
                    p.locator("#native-shared-art-kind").get_by_role("radio",name="Hintergrund",exact=True).check()
                    p.locator("#native-shared-art-fit input[type=checkbox]").check()
                    upload("native-shared-art-source",SOURCES/settings["background"])
                    click("native-shared-art-add");captions.append(name+" / Hintergrund")
                    expect(field("native-shared-art-list")).to_have_value("\n".join(captions))
                    expect(p.locator("#native-shared-art-source input[type=file]")).to_be_attached()
                click("native-shared-art-review")
                expect(field("native-shared-art-status")).to_have_value(re.compile("4 Bilder, \\d+ gemeinsame Kunstfarbplätze"),timeout=240000)
                p.locator("#native-shared-art-preview").screenshot(path=str(output/"studio-room-paintings.png"))
                click("native-shared-art-adopt")
                expect(field("native-shared-art-status")).to_have_value("Bilder übernommen.",timeout=240000)
                raw=prepare_shared_artwork(raw,tuple(ArtSource(name,(SOURCES/settings["background"]).read_bytes(),fit_background=True)
                                     for name,settings in M["rooms"].items())).project
                checkpoint("station-paint-authoring.studio.json")
                accordion("room-story-subtitles")
                for name,settings in M["rooms"].items():
                    room(name);_,_,camera,stationary=room_camera_form_values(raw,name)
                    click("native-camera-reload")
                    expect(field("native-camera-context")).to_have_value(name)
                    fill("native-camera-ego-x",settings["start"][0]);fill("native-camera-ego-y",settings["start"][1])
                    fill("native-camera-cues",camera)
                    p.locator("#native-camera-stationary input[type=checkbox]").set_checked(stationary)
                    click("native-camera-add")
                    expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
                    raw=author_room_camera_plan(raw,name,*settings["start"],camera,stationary)
                    fill("native-walkbox-index",1);await_walkbox_selection(p,name,1)
                    fill("native-walkbox-corners",settings["walkbox"]);click("native-walkbox-add")
                    expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
                    raw=author_room_walkbox(raw,name,1,settings["walkbox"])
                    select(p,"room-story-subtitle-align","Zentriert")
                    for id_,value in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,value)
                    click("room-story-subtitle-save");state_report("Story-Untertitel gespeichert.")
                    raw=author_story_subtitles(raw,name,POSITION)
                    # Existing standard room-entry palette cues, not custom runtime.
                    p.locator("#room-cue-editor").get_by_role("button",name="Neuer Ablauf",exact=True).click()
                    expect(field("room-cue-select")).to_have_value("")
                    fill("room-cue-name","Lesbare Sprechfarben")
                    p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten").check()
                    click("room-cue-save")
                    expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
                    expect(field("room-cue-select")).to_have_value("Lesbare Sprechfarben")
                    raw,cue=save_room_cue(raw,name,None,"Lesbare Sprechfarben",start_on_entry=True,scope="room")
                    for number,(idx,color) in enumerate(INK,1):
                        select(p,"room-cue-action","Raumfarbe setzen")
                        fill("room-cue-value",idx);fill("room-cue-color",color)
                        click("room-cue-add")
                        expect(field("room-cue-status")).to_have_value(f"Aktionen gespeichert: {number} {'Schritt' if number==1 else 'Schritte'}.")
                        raw=edit_room_cue_action(raw,name,cue,"steps","append",kind="Raumfarbe setzen",amount=idx,subtitle=color)
                    print("Room navigation and text",name,flush=True)
                room("Service")
                upload("native-zplane-file",OBJECTS/"service-foreground-mask.png")
                fill("native-zplane-index",1);click("native-zplane-add")
                expect(field("native-project-report")).to_have_value(re.compile("^Z-Ebene 1 für Service gespeichert"))
                raw=import_room_zplane(raw,"Service",1,str(OBJECTS/"service-foreground-mask.png"))
                # Actor foot points correspond to the painted deck. Their talk
                # identity, mask plane and all other native behavior stay bound.
                for actor,label,name,x,y,direction,_,_ in M["actors"]:
                    old=next(a for a in parse_document(raw).actors if a.id==actor)
                    if (old.x,old.y,old.direction)==(x,y,direction):continue
                    select(p,"native-placement-actor",actor)
                    expect(field("native-placement-room")).to_have_value(name)
                    expect(field("native-placement-y")).to_have_value(str(old.y))
                    fill("native-placement-x",x);fill("native-placement-y",y)
                    select(p,"native-placement-direction",direction)
                    click("native-placement-save");state_report("Actor-/Costume-Daten geändert und validiert")
                    raw=move_actor(raw,actor,name,x,y,direction)
                    print("Actual actor anchor",actor,x,y,flush=True)
                room("Service")
                label,key=next((label,key) for label,key in sequence_choices(raw) if key.startswith("Service|AlarmPanel|Push"))
                select(p,"native-condition-sequence",label)
                for n,dy in ((3,111),(4,142)):
                    select(p,"native-action-step-pick",f"{n+1}. {sequence_steps(raw,key)[n]}")
                    expect(field("native-action-step-selection")).to_have_value(re.compile(rf" / Schritt {n+1}$"))
                    current=sequence_step_fields(raw,key,n)
                    expect(field("native-action-y")).to_have_value(str(current[6]))
                    fill("native-action-y",dy);click("native-action-replace")
                    state_report("Interaktionsablauf geändert und validiert")
                    raw=replace_sequence_step(raw,key,n,*current[:6],dy,*current[7:9])
                    expect(field("native-action-steps")).to_have_value(re.compile(rf"\b{dy}\b"))
                checkpoint("station-navigation-authoring.studio.json")
            accordion("full-object-art")
            def object_art(name,obj,x,y,w,h,base,files=()):
                nonlocal raw
                room(name);select(p,"native-hotspot",obj);click("full-object-art-load")
                expect(field("full-object-art-context")).to_have_value(f"{name} / {obj}")
                for axis,value in (("x",x),("y",y),("width",w),("height",h)):
                    fill("full-object-art-"+axis,value)
                p.locator("#full-object-art-base input[type=checkbox]").set_checked(base)
                if files:upload("full-object-art-files",[OBJECTS/f for f in files])
                click("full-object-art-review")
                expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+len(files)} Bildzustände auf gemeinsamer Fläche geprüft"))
                p.locator("#full-object-art-preview").screenshot(path=str(output/f"object-{obj}.png"))
                click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                raw=prepare_full_object_artwork(raw,name,obj,x,y,w,h,base,tuple((OBJECTS/f).read_bytes() for f in files)).project
                print("Actual painted object footprint",obj,flush=True)
            for name,obj,x,y,w,h,f in M["pickups"]:object_art(name,obj,x,y,w,h,False,(f,))
            for name,obj,dest,ox,oy,x,y,w,h,arr in M["exits"]:
                room(name);select(p,"native-hotspot",obj)
                expect(field("native-arrival-target")).to_have_value(re.compile("^"+dest+": (Raumstart|Ankunft) "))
                for control,value in (("native-exit-x",ox),("native-exit-y",oy),("native-arrival-x",arr[0]),("native-arrival-y",arr[1])):fill(control,value)
                click("native-exit-save");state_report(f"Raumausgang {obj} für {name} gespeichert")
                expect(field("native-arrival-target")).to_have_value(f"{dest}: Ankunft {arr[0]},{arr[1]}")
                raw=author_exit_position(raw,name,obj,ox,oy,arrival_position=tuple(arr))
                object_art(name,obj,x,y,w,h,True)
            checkpoint("station-exits-authoring.studio.json")
            for name,obj,ox,oy,x,y,w,h,base,files in M["states"]:
                if obj not in items:
                    # Free native object, unlike the already positioned Story items.
                    room(name);select(p,"native-hotspot",obj);click("native-position-reload")
                    expect(field("native-position-context")).to_have_value(re.compile(r"^Entwurf geladen – "+name+" / "+obj))
                    fill("native-exit-x",ox);fill("native-exit-y",oy)
                    click("native-hotspot-save");state_report(f"Hotspot {obj} für {name} gespeichert")
                    raw=author_hotspot_position(raw,name,obj,ox,oy)
                object_art(name,obj,x,y,w,h,base,files)
                # Full artwork retains the actual absolute walk points. The
                # panoramic Hatch is beyond the Story coordinate extent, so
                # use the existing native per-image walk-point editor (not
                # the separate object-footprint/Story placement control).
                h0=next(h0 for r in parse_document(raw).rooms if r.name==name for h0 in r.hotspots if h0.id==obj)
                for number,_ in h0.image_states():
                    dx,dy=h0.image_walk_offset(number)
                    old=(h0.x+dx,h0.y+dy)
                    if old==(ox,oy):continue
                    select(p,"native-object-walk-image",f"Bild {number}")
                    position=field("native-object-walk-point")
                    expect(position).to_have_value(f"Bild {number}: {old[0]}, {old[1]}")
                    image=visible_preview(p,"native-object-walk-preview")
                    room_width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
                    p.wait_for_function(f"document.querySelector('#native-object-walk-preview img')?.naturalWidth === {room_width}")
                    click_image_pixel(p,image,ox,oy)
                    expect(field("native-project-report")).to_have_value("Anlaufpunkt übernommen.")
                    expect(position).to_have_value(f"Bild {number}: {ox}, {oy}")
                    raw=set_object_image_walk_point(raw,name,obj,number,(ox,oy))
                    print("Actual native image walk-point",obj,number,ox,oy,flush=True)
            checkpoint("station-object-authoring.studio.json")
            # Actual costumes are fitted after final room and object palettes,
            # so the visible source colors reuse the final stable ink.
            accordion("hero-sheet")
            for name,w,t,wide,high,new,gesture in M["crew"]:
                p.locator("#hero-sheet-new input[type=checkbox]").set_checked(new)
                if new:fill("hero-sheet-new-name",name)
                else:select(p,"native-costume-select",name)
                click("hero-sheet-load");expect(field("hero-sheet-context")).to_have_value(name)
                fill("hero-sheet-width",wide);fill("hero-sheet-height",high)
                p.locator("#hero-sheet-gesture input[type=checkbox]").set_checked(gesture)
                upload("hero-sheet-walk",SOURCES/w);upload("hero-sheet-talk",SOURCES/t)
                expected=prepare_hero_sheet(raw,name,(SOURCES/w).read_bytes(),(SOURCES/t).read_bytes(),
                    wide,high,create_new=new,gesture_column=gesture)
                assert expected.colors>=20, (name,"original art colors",expected.colors)
                click("hero-sheet-review")
                expect(field("hero-sheet-summary")).to_have_value(f"{expected.count} Posen · vier Richtungen · {expected.colors} deckende native Farben. Noch nicht übernommen.",timeout=180000)
                p.locator("#hero-sheet-preview").screenshot(path=str(output/f"costume-{name}.png"))
                click("hero-sheet-adopt")
                expect(field("hero-sheet-summary")).to_have_value("Spielfigur übernommen." if new else "Nebenfigur übernommen.")
                expect(field("native-ego-current")).to_have_value("StationHero")
                raw=expected.project
                print("Complete original moving character",name,expected.count,expected.colors,flush=True)
                checkpoint(saved.name if name==M["crew"][-1][0] else f"station-costume-{name}-authoring.studio.json")
            final=parse_document(compose_story_project(story,raw))
            assert final.ego_costume=="StationHero"
            assert len(final.interaction_sequences)==len(original.interaction_sequences)
            # Four accepted cut timings and the whole skippable sequence remain.
            old_cut=next(s for s in original.interaction_sequences if s.hotspot_id=="EvacuationPanel")
            assert next(s for s in final.interaction_sequences if s.hotspot_id=="EvacuationPanel")==old_cut
            assert [(a.id,a.costume,a.room,a.talk_hotspot,a.initial_zclip) for a in final.actors]==[
                (a.id,a.costume,a.room,a.talk_hotspot,a.initial_zclip) for a in original.actors]
            download(p,"native-game-export-button","native-game-export-file",desktop)
            open_project(saved,430);select_studio_tab(p,"Native Interaktionsabläufe")
            expect(field("native-ego-current")).to_have_value("StationHero")
            for name in M["rooms"]:
                room(name);p.locator("#native-workspace-image").screenshot(path=str(output/f"room-{name}-mobile.png"))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert desktop.read_bytes()==mobile.read_bytes()
            with ZipFile(desktop) as game:
                assert parse_document(game.read("project.json").decode())==final
        except Exception:
            if p is not None:p.screenshot(path=str(output/"station-studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(Path(sys.argv[1]),Path(sys.argv[2]),len(sys.argv)>3 and sys.argv[3]=="resume")

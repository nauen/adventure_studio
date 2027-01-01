"""Normal Studio authoring of Sternzeichen's four-room original-world media."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import re, json, sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_scene_asset import scene_image_request, bind_scene_image, background_asset
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import object_image_request, bind_object_images
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.studio_sequences import author_room_walkbox, author_room_camera_plan, author_exit_position, author_story_subtitles
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_hero_sheet import prepare_hero_sheet
from adventure_studio.studio_actors import move_actor, set_actor_talk_target
from gradio_browser_lighthouse import click_image_pixel, visible_preview, await_walkbox_selection
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="92be52100495ba98b9651a1a95d4df0c7d4993d611aafa8f0dc17f3b0d19609c"
A,D,W="ChartArchive","WeatherDeck","Werkraum"
ACTOR="SpeakerJonas"
COSTUME="JonasOriginal"

def author(source,assets,requests,out,resume=None):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    manifest=json.loads((assets/"media-sources.json").read_text())["sha256"]
    for file,h in manifest.items():assert sha256((assets/file).read_bytes()).hexdigest()==h
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None;current=None;path=source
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
            select_studio_tab(p,"Native Interaktionsabläufe");current=None
        def room(name):
            nonlocal current
            if current!=name:select(p,"native-room",name);current=name
            expect(field("native-workspace-context")).to_have_value(name)
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            # The normal combined Story save explicitly regenerates the
            # derived native layer (including unpainted answer graphics).
            # Compare the exact canonical expected file, not just a
            # pre-serialization transient native model.
            expected=canonical_studio_project(story,raw)
            assert ss==story and path.read_text()==expected,name
            before,after=parse_document(raw),parse_document(rr)
            if before!=after:
                for a,b in zip(before.rooms,after.rooms,strict=True):
                    if a!=b:print("Canonical roundtrip:",a.name,[k for k in a.__dataclass_fields__ if getattr(a,k)!=getattr(b,k)],flush=True)
                assert replace(after,rooms=before.rooms)==before,name
                for a,b in zip(before.rooms,after.rooms,strict=True):
                    assert a.pixels==b.pixels and a.palette==b.palette,name
                    for h in a.hotspots:
                        if h.authored_sprite:
                            assert h==next(q for q in b.hotspots if q.id==h.id),(name,h.id)
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def background(name,file):
            nonlocal raw,story
            room(name)
            image=assets/file;data=image.read_bytes()
            request=(requests/f"{name}-image-request.json").read_text()
            assert request==scene_image_request(story,raw,name)
            origin=f"OpenAI ImageGen / Sternzeichen / geprüfter Story-Bildauftrag {sha256(request.encode()).hexdigest()}"
            checked=prepare_scene_artwork(raw,name,data,200,(),True).project
            want=bind_scene_image(story,checked,name,data,origin)
            ref=background_asset(parse_story_document(want),name)
            accordion("scene-artwork","scene-artwork-load");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(name)
            accordion("scene-image-brief","scene-image-request")
            expect(field("scene-image-request")).to_have_value(request)
            p.locator("#scene-image-bind input[type=checkbox]").check()
            fill("scene-image-origin",origin);fill("scene-artwork-height",200)
            p.locator("#scene-artwork-source input[type=file]").set_input_files(str(image))
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
            expect(field("scene-image-approval")).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN[\\s\\S]*"+ref.digest))
            p.locator("#scene-artwork-preview").screenshot(path=str(out/f"{name}-native-vorschau.png"))
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            expect(field("scene-image-approval")).to_have_value(re.compile(ref.digest))
            story=want;raw=checked
        def layout(name,width):
            nonlocal raw
            room(name)
            corners=f"10,126; {width-11},126; {width-11},141; 10,141"
            fill("native-walkbox-index",1);await_walkbox_selection(p,name,1)
            fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
            raw=author_room_walkbox(raw,name,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(name)
            fill("native-camera-ego-x",64);fill("native-camera-ego-y",132);fill("native-camera-cues","follow_ego")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,name,64,132,"follow_ego",True)
            accordion("room-story-subtitles","room-story-subtitle-save")
            select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,name,SpeechPlacement.from_form(160,18,"center",304))
        def object_art(name,obj,box,base,file=None,crop=False,mask=""):
            nonlocal raw,story
            room(name);select(p,"native-hotspot",obj)
            accordion("full-object-art","full-object-art-load");click("full-object-art-load")
            expect(field("full-object-art-context")).to_have_value(f"{name} / {obj}")
            for axis,v in zip(("x","y","width","height"),box):fill("full-object-art-"+axis,v)
            p.locator("#full-object-art-base input").set_checked(base)
            data=((assets/file).read_bytes(),) if file else ()
            want=prepare_full_object_artwork(raw,name,obj,*box,base,data,crop,mask,0).project
            if file:
                accordion("object-image-brief","object-image-request-load")
                click("object-image-request-load")
                expect(field("object-image-request")).to_have_value(object_image_request(story,raw,name,obj,box))
                p.locator("#object-image-reference").scroll_into_view_if_needed()
                expect(p.locator("#object-image-reference img")).to_be_visible()
                p.locator("#object-image-crop input[type=checkbox]").set_checked(crop)
                if mask:fill("object-image-polygons",mask)
                p.locator("#object-image-bind input[type=checkbox]").check()
                origin="OpenAI ImageGen / Sternzeichen / unverändertes Original-PNG"
                fill("object-image-origin",origin)
                new_story=bind_object_images(story,want,name,obj,data,origin)
                ref=parse_story_document(new_story).assets[-1]
            p.locator("#full-object-art-files input[type=file]").set_input_files(str(assets/file) if file else [])
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+int(bool(file))} Bildzustände auf gemeinsamer Fläche geprüft"))
            if file:expect(field("object-image-approval")).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN[\\s\\S]*"+ref.digest))
            p.locator("#full-object-art-preview").screenshot(path=str(out/f"{obj}-native-vorschau.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            if file:story=new_story
            raw=want
        def approach(name,obj,point):
            nonlocal raw
            room(name);select(p,"native-hotspot",obj);select(p,"native-object-walk-image","Bild 1")
            view=visible_preview(p,"native-object-walk-preview")
            w=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
            p.wait_for_function(f"document.querySelector('#native-object-walk-preview img')?.naturalWidth === {w}")
            click_image_pixel(p,view,*point)
            expect(field("native-object-walk-point")).to_have_value(f"Bild 1: {point[0]}, {point[1]}")
            raw=set_object_image_walk_point(raw,name,obj,1,point)
        def exit_pos(name,obj,x,y,arrival):
            nonlocal raw
            room(name);select(p,"native-hotspot",obj);click("native-position-reload")
            expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {name} / {obj}:"))
            for id_,v in (("native-exit-x",x),("native-exit-y",y),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(id_,v)
            click("native-exit-save");expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
            raw=author_exit_position(raw,name,obj,x,y,arrival_position=arrival)
        def route_art(name,obj,box,arrival,point,file=None):
            object_art(name,obj,box,not bool(file),file)
            approach(name,obj,point)
            exit_pos(name,obj,box[0],box[1],arrival)
        try:
            if resume is not None:
                assert sha256(resume.read_bytes()).hexdigest()=="581a35ab2309c820d8e2afa1350600f11ee135e70a2bff574c3163e8519e4e72"
                # Confirm the actual previously reviewed/adopted ChartArchive
                # checkpoint is precisely the expected canonical normal save.
                data=(assets/"chart-archive-original.png").read_bytes()
                request=(requests/f"{A}-image-request.json").read_text()
                origin=f"OpenAI ImageGen / Sternzeichen / geprüfter Story-Bildauftrag {sha256(request.encode()).hexdigest()}"
                checked=prepare_scene_artwork(raw,A,data,200,(),True).project
                wanted=bind_scene_image(story,checked,A,data,origin)
                assert resume.read_text()==canonical_studio_project(wanted,checked)
                story,raw=parse_studio_project(resume.read_text());path=resume
                print("Verified actual adopted ChartArchive checkpoint; continuing from the saved Studio project.",flush=True)
            else:
                open_project(source)
                background(A,"chart-archive-original.png");save("01-chart-art")
            open_project(path)
            background(D,"weather-deck-panorama-original.png");save("02-deck-art")
            for name,w in ((A,320),(D,640)):
                open_project(path);layout(name,w);save(f"03-{name}-layout")
            for name,obj,box,arrival,point,file in (
                (W,"DoorRouteArchiveRoute",(16,16,64,112),(48,132),(48,132),"archive-entry-original.png"),
                (A,"BackRouteArchiveRoute",(8,24,48,104),(64,132),(32,132),None),
                (A,"DoorRouteDeckRoute",(264,24,48,104),(56,132),(288,132),None),
                (D,"BackRouteDeckRoute",(8,8,56,120),(280,132),(40,132),None)):
                open_project(path);route_art(name,obj,box,arrival,point,file);save("04-"+obj)
            for name,obj,box,file in (
                (A,"ItemCalibration",(200,100,24,16),"calibration-card-original.png"),
                (D,"ItemWeatherStrip",(352,100,32,16),"weather-strip-original.png")):
                open_project(path);object_art(name,obj,box,False,file,True);save("05-"+obj)
            open_project(path)
            mask="35,63; 57,63; 57,84; 35,84"
            object_art(D,"DoorLocalReadWeather",(480,0,80,136),True,"weather-meter-used-original.png",False,mask)
            approach(D,"DoorLocalReadWeather",(520,133));save("06-weather-meter")
            open_project(path);room(A);accordion("hero-sheet","hero-sheet-load")
            p.locator("#hero-sheet-new input[type=checkbox]").check()
            fill("hero-sheet-new-name",COSTUME)
            select(p,"hero-sheet-new-target","Jonas (ChartArchive)")
            click("hero-sheet-load");expect(field("hero-sheet-context")).to_have_value(f"{COSTUME} → {ACTOR}")
            p.locator("#hero-sheet-gesture input[type=checkbox]").check()
            p.locator("#hero-sheet-walk input[type=file]").set_input_files(str(assets/"jonas-walk-original.png"))
            p.locator("#hero-sheet-talk input[type=file]").set_input_files(str(assets/"jonas-talk-original.png"))
            want=prepare_hero_sheet(raw,COSTUME,(assets/"jonas-walk-original.png").read_bytes(),
                                    (assets/"jonas-talk-original.png").read_bytes(),30,44,
                                    create_new=True,gesture_column=True,actor_id=ACTOR)
            click("hero-sheet-review")
            expect(field("hero-sheet-summary")).to_have_value(f"28 Posen · vier Richtungen · {want.colors} deckende native Farben. Noch nicht übernommen.")
            p.locator("#hero-sheet-preview").screenshot(path=str(out/"jonas-native-bewegung.png"))
            click("hero-sheet-adopt");expect(field("hero-sheet-summary")).to_have_value("Nebenfigur übernommen.")
            raw=want.project;save("07-original-jonas")
            open_project(path);room(A)
            select(p,"native-placement-actor",ACTOR)
            select(p,"native-placement-room",A)
            fill("native-placement-x",236);fill("native-placement-y",132);select(p,"native-placement-direction","W")
            click("native-placement-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=move_actor(raw,ACTOR,A,236,132,"W")
            current=None;room(A);select(p,"native-hotspot","Jonas");select(p,"native-action-actor",ACTOR)
            click("native-actor-talk-save");expect(field("native-project-report")).to_have_value("Actor-/Costume-Daten geändert und validiert")
            raw=set_actor_talk_target(raw,ACTOR,A,"Jonas")
            save("sternzeichen-media-authoring")
            model=parse_document(raw)
            assert model.ego_costume==old.ego_costume
            assert tuple(a for a in model.actors if a.id!=ACTOR)==tuple(a for a in old.actors if a.id!=ACTOR)
            assert all(c in model.costumes for c in old.costumes)
            assert len(next(c for c in model.costumes if c.name==COSTUME).frames)==28
            assert all(c in model.dialogue_voice_cues for c in old.dialogue_voice_cues)
            assert all(c in model.room_cues for c in old.room_cues)
            for original in old.rooms:
                if original.name in ("Werkraum","Kuppel"):
                    retained=next(r for r in model.rooms if r.name==original.name)
                    assert retained.pixels==original.pixels and retained.palette[:len(original.palette)]==original.palette
            print("Four original painted scenes, existing art and actors protected, actual new paths/props and 28-pose separate NPC adopted in normal Studio.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

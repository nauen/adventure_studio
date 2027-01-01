"""Actual provider result -> reviewed linked room art -> playable Studio export."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_scene_asset import scene_image_request, bind_scene_image, background_asset, room_image_digest
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.studio_sequences import author_room_walkbox,author_room_camera_plan,author_exit_position,author_story_subtitles
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_lighthouse import click_image_pixel,visible_preview,await_walkbox_selection
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

ROOM,HUT="SignalArchiv","WatchHut"
CARD,ENTRY,RETURN="ItemCallCard","DoorRouteArchivWeg","BackRouteArchivWeg"
SOURCE_SHA="f041d75547d8d27f13af85ac1af7f991c843b208cf53df89084ff4e0643a994a"
REQUEST_SHA="c31ad077fa6a5f4c1ab7a5e54e2d7dde3420b0a8e72e489e72afe4a2649a9601"
IMAGE_SHA="2cb4d3b101ec9485af7ed326400c61432e53fe931c4277c9020bcf75e6f35a9e"
ORIGIN="OpenAI ImageGen / Funkarchiv / Auftrag "+REQUEST_SHA
FIT=176

def author(src,request,assets,out):
    assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
    assert sha256(request.read_bytes()).hexdigest()==REQUEST_SHA
    image=assets/"funkarchiv-provider-original.png"
    assert sha256(image.read_bytes()).hexdigest()==IMAGE_SHA
    story,raw=parse_studio_project(src.read_text())
    original_story=story;old=parse_document(raw);rooms={r.name:r for r in old.rooms}
    assert request.read_text()==scene_image_request(story,raw,ROOM)
    assert rooms[ROOM].geometry.room_width==640 and not rooms[ROOM].authored_background
    expected_art=prepare_scene_artwork(raw,ROOM,image.read_bytes(),FIT,(),True).project
    wanted_story=bind_scene_image(story,expected_art,ROOM,image.read_bytes(),ORIGIN)
    expected_ref=background_asset(parse_story_document(wanted_story),ROOM)
    assert IMAGE_SHA in expected_ref.source_id
    out.mkdir(parents=True,exist_ok=True)
    final=out/"funkarchiv.studio.json";game=out/"funkarchiv.zip";mobile=out/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None;current=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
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
        def save(path,want):
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and parse_document(rr)==parse_document(want)
            print("Ordinary Studio checkpoint:",path.name,flush=True)
            return rr
        def art(room_name,obj,x,y,w,h,base,filename):
            nonlocal raw
            room(room_name);select(p,"native-hotspot",obj)
            click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{room_name} / {obj}")
            for n,v in (("x",x),("y",y),("width",w),("height",h)):fill("full-object-art-"+n,v)
            p.locator("#full-object-art-base input").set_checked(base)
            files=p.locator("#full-object-art-files input[type=file]")
            files.set_input_files(str(assets/filename) if filename else [])
            click("full-object-art-review")
            count=int(base)+int(bool(filename))
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{count} Bildzustände auf gemeinsamer Fläche geprüft"))
            p.locator("#full-object-art-preview").screenshot(path=str(out/f"{obj}-studio.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            raw=prepare_full_object_artwork(raw,room_name,obj,x,y,w,h,base,((assets/filename).read_bytes(),) if filename else ()).project
        def approach(room_name,obj,point):
            nonlocal raw
            room(room_name);select(p,"native-hotspot",obj);select(p,"native-object-walk-image","Bild 1")
            view=visible_preview(p,"native-object-walk-preview")
            w=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==room_name)
            p.wait_for_function(f"document.querySelector('#native-object-walk-preview img')?.naturalWidth === {w}")
            click_image_pixel(p,view,*point)
            expect(field("native-object-walk-point")).to_have_value(f"Bild 1: {point[0]}, {point[1]}")
            raw=set_object_image_walk_point(raw,room_name,obj,1,point)
        def exit_position(room_name,obj,x,y,arrival):
            nonlocal raw
            room(room_name);select(p,"native-hotspot",obj);click("native-position-reload")
            expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {room_name} / {obj}:"))
            for id_,value in (("native-exit-x",x),("native-exit-y",y),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(id_,value)
            click("native-exit-save")
            expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {room_name} gespeichert")
            raw=author_exit_position(raw,room_name,obj,x,y,arrival_position=arrival)
        def art_control():
            p.locator("#scene-artwork button").first.press("Enter");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(ROOM)
            p.locator("#scene-image-brief button").first.press("Enter")
        try:
            open_project(src);room(ROOM);art_control()
            expect(field("scene-image-request")).to_have_value(request.read_text())
            p.locator("#scene-image-bind input[type=checkbox]").check()
            fill("scene-image-origin",ORIGIN);fill("scene-artwork-height",FIT)
            p.locator("#scene-artwork-source input[type=file]").set_input_files(str(image))
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
            expect(field("scene-image-approval")).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN[\\s\\S]*"+expected_ref.digest))
            p.locator("#scene-artwork-preview").screenshot(path=str(out/"funkarchiv-stage-guide.png"))
            p.locator("#scene-image-brief").screenshot(path=str(out/"funkarchiv-approval-preview.png"))
            unchanged=out/"funkarchiv-preview-only.studio.json"
            download(p,"studio-project-save","studio-project-download",unchanged)
            assert unchanged.read_bytes()==src.read_bytes()
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            expect(field("scene-image-approval")).to_have_value(re.compile(expected_ref.digest))
            story=wanted_story;raw=expected_art
            path=out/"funkarchiv-bound-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(ROOM);art_control()
            expect(field("scene-image-approval")).to_have_value(re.compile(expected_ref.digest))
            expect(p.locator("#scene-image-detach")).to_be_enabled()
            fill("native-walkbox-index",1);await_walkbox_selection(p,ROOM,1)
            corners="10,122; 629,122; 629,141; 10,141";fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {ROOM} gespeichert"))
            raw=author_room_walkbox(raw,ROOM,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(ROOM)
            fill("native-camera-ego-x",88);fill("native-camera-ego-y",132);fill("native-camera-cues","")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,ROOM,88,132,"",True)
            p.locator("#room-story-subtitles button").first.press("Enter");select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,ROOM,SpeechPlacement.from_form(160,18,"center",304))
            path=out/"funkarchiv-layout-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(ROOM);p.locator("#full-object-art button").first.press("Enter")
            art(ROOM,CARD,184,64,24,16,False,"callsign-source.png");approach(ROOM,CARD,(196,132))
            art(ROOM,RETURN,24,16,80,112,True,None);approach(ROOM,RETURN,(64,132))
            exit_position(ROOM,RETURN,24,16,(40,132))
            path=out/"funkarchiv-props-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(HUT);p.locator("#full-object-art button").first.press("Enter")
            art(HUT,ENTRY,8,48,48,72,False,"hut-left-door-source.png");approach(HUT,ENTRY,(32,130))
            exit_position(HUT,ENTRY,8,48,(88,132))
            path=out/"funkarchiv-route-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(ROOM)
            p.locator("#room-ambience button").first.press("Enter");click("room-ambience-load")
            expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source","WatchHut: WatchHutWache")
            picker=p.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=ROOM,exact=True).click()
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{ROOM}: {ROOM}Wache"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,"WatchHut|WatchHutWache",[ROOM],"Wache","Nachtwache",False).project
            raw=save(final,raw)
            new=parse_document(raw);original={r.name:r for r in old.rooms};updated={r.name:r for r in new.rooms}
            assert new.actors==old.actors and new.costumes==old.costumes and new.dialogue_voice_cues==old.dialogue_voice_cues
            assert room_image_digest(updated[ROOM])==expected_ref.digest
            for name in ("StartKai","GoalKajute",HUT):
                assert updated[name].pixels==original[name].pixels and updated[name].palette==original[name].palette
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430);room(ROOM);art_control()
            expect(field("scene-image-approval")).to_have_value(re.compile(expected_ref.digest))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as arc:assert parse_document(arc.read("project.json").decode())==new
            print("Actual original provider PNG, reviewed binding (including source and native hash), native artwork/props/routes and linked mobile re-open/export.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

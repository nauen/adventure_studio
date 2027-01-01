"""Continue the actual reviewed Story via ordinary painted-room authoring."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.studio_sequences import author_room_walkbox,author_room_camera_plan,author_exit_position,author_story_subtitles
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_lighthouse import click_image_pixel,visible_preview,await_walkbox_selection
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

HUT,KAI,CABIN="WatchHut","StartKai","GoalKajute"
KEY,SLIP,DOOR,RETURN,RADIO="ItemOfficeKey","ItemCourseSlip","DoorRouteOfficeExit","BackRouteOfficeExit","DoorLocalFunkruf"
SAVED_REVIEW_SHA="347d0490eb53595be8448f1f2aefb9cf328de08d9fa1f3b243178dd6111b7347"
def author(src,assets,out):
    assert sha256(src.read_bytes()).hexdigest()==SAVED_REVIEW_SHA
    story,raw=parse_studio_project(src.read_text())
    old=parse_document(raw);rooms={r.name:r for r in old.rooms}
    assert rooms[HUT].geometry.room_width==320
    # Actual authored palette proves why a generated new inventory color
    # cannot be inherited by matching its numerical fixture slot.
    assert rooms[HUT].palette[:9]==rooms[KAI].palette[:9]
    assert rooms[HUT].palette[9]!=rooms[KAI].palette[9]
    assert rooms[HUT].palette[9] in rooms[KAI].palette
    expected_art=prepare_scene_artwork(raw,HUT,(assets/"watch-hut-source.png").read_bytes(),200,(),True).project
    check=parse_document(expected_art);painted={r.name:r for r in check.rooms}
    for name in (KAI,CABIN):
        assert painted[name].pixels==rooms[name].pixels and painted[name].palette==rooms[name].palette
    assert painted[HUT].palette==rooms[KAI].palette and painted[HUT].authored_background
    for before,after in zip(rooms[HUT].hotspots,painted[HUT].hotspots):
        for (n,a),(m,b) in zip(before.image_states(),after.image_states()):
            assert n==m and tuple(rooms[HUT].palette[i] for i in a.pixels)==tuple(painted[HUT].palette[i] for i in b.pixels)
    print("New generated room inherits the actual existing shared colors while preserving all old pixels and generated object RGBs.",flush=True)
    out.mkdir(parents=True,exist_ok=True)
    final=out/"funkwache.studio.json";game=out/"funkwache.zip";mobile=out/"mobil.zip"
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
        def approach(room_name,obj,point,states):
            nonlocal raw
            room(room_name);select(p,"native-hotspot",obj)
            for n in states:
                select(p,"native-object-walk-image",f"Bild {n}")
                view=visible_preview(p,"native-object-walk-preview")
                w=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==room_name)
                p.wait_for_function(f"document.querySelector('#native-object-walk-preview img')?.naturalWidth === {w}")
                click_image_pixel(p,view,*point)
                expect(field("native-object-walk-point")).to_have_value(f"Bild {n}: {point[0]}, {point[1]}")
                raw=set_object_image_walk_point(raw,room_name,obj,n,point)
        def exit_position(room_name,obj,x,y,arrival):
            nonlocal raw
            room(room_name);select(p,"native-hotspot",obj);click("native-position-reload")
            expect(field("native-position-context")).to_have_value(re.compile(f"Entwurf geladen – {room_name} / {obj}:"))
            for id_,value in (("native-exit-x",x),("native-exit-y",y),("native-arrival-x",arrival[0]),("native-arrival-y",arrival[1])):fill(id_,value)
            click("native-exit-save")
            expect(field("native-project-report")).to_have_value(f"Raumausgang {obj} für {room_name} gespeichert")
            raw=author_exit_position(raw,room_name,obj,x,y,arrival_position=arrival)
        try:
            open_project(src);room(HUT)
            p.locator("#scene-artwork button").first.press("Enter");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(HUT)
            fill("scene-artwork-height",200)
            p.locator("#scene-artwork-source input[type=file]").set_input_files(str(assets/"watch-hut-source.png"))
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value(re.compile("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen."))
            p.locator("#scene-artwork-preview").screenshot(path=str(out/"funkwache-gemaelde.png"))
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            raw=expected_art
            path=out/"funkwache-painted-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(HUT)
            fill("native-walkbox-index",1);await_walkbox_selection(p,HUT,1)
            corners="10,114; 309,114; 309,141; 10,141";fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {HUT} gespeichert"))
            raw=author_room_walkbox(raw,HUT,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(HUT)
            fill("native-camera-ego-x",140);fill("native-camera-ego-y",128);fill("native-camera-cues","")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,HUT,140,128,"",True)
            p.locator("#room-story-subtitles button").first.press("Enter")
            select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,HUT,SpeechPlacement.from_form(160,18,"center",304))
            path=out/"funkwache-layout-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(HUT)
            p.locator("#full-object-art button").first.press("Enter")
            art(HUT,KEY,112,88,16,16,False,"office-key-source.png");approach(HUT,KEY,(118,126),(1,))
            art(HUT,DOOR,224,56,40,64,True,"door-open-source.png");approach(HUT,DOOR,(208,126),(1,2))
            exit_position(HUT,DOOR,224,56,(244,132))
            art(HUT,RADIO,72,56,40,40,True,"radio-green-source.png");approach(HUT,RADIO,(132,126),(1,2))
            path=out/"funkwache-objects-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(KAI);p.locator("#full-object-art button").first.press("Enter")
            art(KAI,RETURN,224,64,40,56,True,None);approach(KAI,RETURN,(244,132),(1,))
            exit_position(KAI,RETURN,224,64,(248,130))
            art(KAI,SLIP,160,104,16,16,False,"course-slip-source.png")
            path=out/"funkwache-complete-art-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(HUT)
            p.locator("#room-ambience button").first.press("Enter");click("room-ambience-load")
            expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source","StartKai: StartKaiWache")
            picker=p.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=HUT,exact=True).click()
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{HUT}: {HUT}Wache"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,"StartKai|StartKaiWache",[HUT],"Wache","Nachtwache",False).project
            raw=save(final,raw)
            new=parse_document(raw);original={r.name:r for r in old.rooms};updated={r.name:r for r in new.rooms}
            assert new.actors==old.actors and new.costumes==old.costumes and new.dialogue_voice_cues==old.dialogue_voice_cues
            for name in (KAI,CABIN):
                assert updated[name].pixels==original[name].pixels and updated[name].palette==original[name].palette
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as arc:assert parse_document(arc.read("project.json").decode())==new
            print("Painted new room, both routes, puzzle states, portable original props, walkable layout and ambience saved; exact desktop/mobile native export.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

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

START,GOAL="Werkraum","Kuppel"
SOURCE_SHA="e0f4b4ca611eb5cac5a4aec842c53bfd6308882efc2faffa67f4006c777bb326"
REQUESTS={
    START:("b34bb3139f28050d7b05d3d910ffa857eafe8594f1a8355cb08fc092714df97b","e7b44af403e16dfa11ab5572cb48b492941a58a4b9db4c1cb2bbd8e4f84f0d21",176),
    GOAL:("5efddcb06c01ba09f6fad75dbe3acad93aa6c94fb3e1a3f40c1801442071bbc1","fd5d118cb480c61e2571b12f8531dc3bb95fac3308a4ed11f0da63d8ad3034d9",168),
}

def author(src,requests,assets,out):
    assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(src.read_text())
    original_story=story;old=parse_document(raw);rooms={r.name:r for r in old.rooms}
    assert set(rooms)=={START,GOAL}
    assert rooms[START].geometry.room_width==640 and rooms[GOAL].geometry.room_width==320
    out.mkdir(parents=True,exist_ok=True)
    refs={}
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
        def art_control(name):
            p.locator("#scene-artwork button").first.press("Enter");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(name)
            p.locator("#scene-image-brief button").first.press("Enter")
        try:
            path=src
            for name,(request_sha,image_sha,fit) in REQUESTS.items():
                request=requests/f"{name}-image-request.json"
                image=assets/f"{name}-provider-original.png"
                assert sha256(request.read_bytes()).hexdigest()==request_sha
                assert sha256(image.read_bytes()).hexdigest()==image_sha
                assert request.read_text()==scene_image_request(story,raw,name)
                origin=f"OpenAI ImageGen / Sternzeichen / Auftrag {request_sha}"
                expected=prepare_scene_artwork(raw,name,image.read_bytes(),fit,(),False).project
                wanted=bind_scene_image(story,expected,name,image.read_bytes(),origin)
                ref=background_asset(parse_story_document(wanted),name);refs[name]=ref
                assert image_sha in ref.source_id
                open_project(path);room(name);art_control(name)
                expect(field("scene-image-request")).to_have_value(request.read_text())
                p.locator("#scene-image-bind input[type=checkbox]").check()
                p.locator("#scene-artwork-ui-colors input[type=checkbox]").uncheck()
                fill("scene-image-origin",origin);fill("scene-artwork-height",fit)
                p.locator("#scene-artwork-source input[type=file]").set_input_files(str(image))
                click("scene-artwork-review")
                expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
                expect(field("scene-image-approval")).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN[\\s\\S]*"+ref.digest))
                p.locator("#scene-artwork-preview").screenshot(path=str(out/f"{name}-stage-guide.png"))
                unchanged=out/f"{name}-preview-only.studio.json"
                download(p,"studio-project-save","studio-project-download",unchanged)
                assert unchanged.read_bytes()==path.read_bytes()
                click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
                story=wanted;raw=expected
                path=out/f"{name}-bound-authoring.studio.json";raw=save(path,raw)
            for name in (START,GOAL):
                open_project(path);room(name);art_control(name)
                expect(field("scene-image-approval")).to_have_value(re.compile(refs[name].digest))
                width=next(r.geometry.room_width for r in parse_document(raw).rooms if r.name==name)
                fill("native-walkbox-index",1);await_walkbox_selection(p,name,1)
                corners=f"10,122; {width-11},122; {width-11},141; 10,141";fill("native-walkbox-corners",corners);click("native-walkbox-add")
                expect(field("native-project-report")).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
                raw=author_room_walkbox(raw,name,1,corners)
                click("native-camera-reload");expect(field("native-camera-context")).to_have_value(name)
                ego=65 if name==START else 50
                fill("native-camera-ego-x",ego);fill("native-camera-ego-y",132);fill("native-camera-cues","")
                p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
                expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
                raw=author_room_camera_plan(raw,name,ego,132,"",True)
                p.locator("#room-story-subtitles button").first.press("Enter");select(p,"room-story-subtitle-align","Zentriert")
                for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
                click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
                raw=author_story_subtitles(raw,name,SpeechPlacement.from_form(160,18,"center",304))
                path=out/f"{name}-layout-authoring.studio.json";raw=save(path,raw)
            r={r.name:r for r in parse_document(raw).rooms}
            entry=next(h.id for h in r[START].hotspots if h.exit_destination==GOAL)
            back=next(h.id for h in r[GOAL].hotspots if h.exit_destination==START)
            scope=next(rule.target_id for rule in r[GOAL].use_rules if rule.item_id=="ItemStarDisc")
            print("Actual native objects",entry,back,scope,flush=True)
            open_project(path);room(START);p.locator("#full-object-art button").first.press("Enter")
            art(START,"ItemCrank",136,80,24,16,False,"crank-source.png")
            art(START,entry,504,0,112,128,True,"door-state-source.png");approach(START,entry,(558,132))
            exit_position(START,entry,504,0,(50,132))
            path=out/"Werkraum-props-authoring.studio.json";raw=save(path,raw)
            open_project(path);room(GOAL);p.locator("#full-object-art button").first.press("Enter")
            art(GOAL,"ItemStarDisc",152,92,16,16,False,"star-disc-source.png");approach(GOAL,"ItemStarDisc",(160,132))
            art(GOAL,back,16,20,56,112,True,None);approach(GOAL,back,(48,132))
            exit_position(GOAL,back,16,20,(558,132))
            art(GOAL,scope,184,0,128,128,True,"telescope-state-source.png");approach(GOAL,scope,(180,132))
            final=out/"sternzeichen-original-layout.studio.json";raw=save(final,raw)
            new=parse_document(raw)
            for n in refs:assert room_image_digest(next(r for r in new.rooms if r.name==n))==refs[n].digest
            assert new.actors==old.actors and new.costumes==old.costumes
            print("Both original approved rooms, explicit walkable floor, original inventory props and native puzzle states authored and saved.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

"""Ordinary Studio: extend the exact accepted game with provider-originated original art."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_ai_review import start_review,choices,check_selection
from adventure_studio.studio_sequences import compose_story_project,author_room_walkbox,author_room_camera_plan,author_exit_position,author_story_subtitles
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from adventure_studio.studio_scene_asset import scene_image_request,bind_scene_image,background_asset
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import object_image_request,bind_object_images
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_room_ambience import prepare_room_ambience
from adventure_studio.story_document import parse_story_document
from gradio_browser_lighthouse import click_image_pixel,visible_preview,await_walkbox_selection
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="5306bad5577e15bac85a308a4ad15e0bf862f5b9837b062571472c90beeb2287"
A,M="ChartArchive","MeridianChamber"
FWD,BACK,LENS="DoorRouteMeridianRoute","BackRouteMeridianRoute","ItemPolarisLens"

def author(source,assets,out,calls):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    outline=(assets/"meridian-outline.json").read_text()
    draft,_=start_review(story,outline)
    labels=choices(draft)
    checked=check_selection(story,draft,[key for label,key in labels])
    new_story=checked.proposal.edit.story_json
    new_raw=compose_story_project(new_story,raw)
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
        def save(name):
            nonlocal path,raw
            path=out/(name+".studio.json")
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            expected=canonical_studio_project(story,raw)
            assert ss==story and path.read_text()==expected,name
            raw=rr
            print("Ordinary Studio checkpoint:",name,sha256(path.read_bytes()).hexdigest(),flush=True)
        def background():
            nonlocal raw,story
            room(M)
            data=(assets/"meridian-room.png").read_bytes()
            request=scene_image_request(story,raw,M)
            accordion("scene-artwork","scene-artwork-load");click("scene-artwork-load")
            expect(field("scene-artwork-context")).to_have_value(M)
            accordion("scene-image-brief","scene-image-request")
            expect(field("scene-image-request")).to_have_value(request)
            p.locator("#scene-image-generate-confirm input[type=checkbox]").check()
            click("scene-image-generate")
            expect(field("scene-image-generate-status")).to_have_value(re.compile("Original-PNG erzeugt"))
            origin=field("scene-image-origin").input_value()
            assert "kein Liveaufruf" in origin and origin.endswith(sha256(data).hexdigest())
            expect(p.locator("#scene-image-bind input[type=checkbox]")).to_be_checked()
            # Provider result remains unapproved; a normal save proves draft did not mutate the project.
            before=canonical_studio_project(story,raw)
            download(p,"studio-project-save","studio-project-download",out/"provider-draft-not-applied.studio.json")
            assert (out/"provider-draft-not-applied.studio.json").read_text()==before
            fill("scene-artwork-height",200)
            result=prepare_scene_artwork(raw,M,data,200,(),True).project
            want=bind_scene_image(story,result,M,data,origin)
            ref=background_asset(parse_story_document(want),M)
            click("scene-artwork-review")
            expect(field("scene-artwork-status")).to_have_value("Kulisse und 0 Klickbereiche geprüft. Noch nicht übernommen.")
            expect(field("scene-image-approval")).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*"+ref.digest))
            p.locator("#scene-artwork-preview").screenshot(path=str(out/"meridian-native-vorschau.png"))
            click("scene-artwork-adopt");expect(field("scene-artwork-status")).to_have_value("Bilder übernommen.")
            raw,story=result,want
        def layout():
            nonlocal raw
            room(M)
            corners="10,126; 629,126; 629,141; 10,141"
            fill("native-walkbox-index",1);await_walkbox_selection(p,M,1)
            fill("native-walkbox-corners",corners);click("native-walkbox-add")
            expect(field("native-project-report")).to_have_value(re.compile("Walkbox 1 für "+M+" gespeichert"))
            raw=author_room_walkbox(raw,M,1,corners)
            click("native-camera-reload");expect(field("native-camera-context")).to_have_value(M)
            fill("native-camera-ego-x",92);fill("native-camera-ego-y",132);fill("native-camera-cues","follow_ego")
            p.locator("#native-camera-stationary input[type=checkbox]").check();click("native-camera-add")
            expect(field("native-project-report")).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
            raw=author_room_camera_plan(raw,M,92,132,"follow_ego",True)
            accordion("room-story-subtitles","room-story-subtitle-save")
            select(p,"room-story-subtitle-align","Zentriert")
            for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
            click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
            raw=author_story_subtitles(raw,M,SpeechPlacement.from_form(160,18,"center",304))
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
                p.locator("#object-image-generate-confirm input[type=checkbox]").check()
                click("object-image-generate")
                expect(field("object-image-generate-status")).to_have_value(re.compile("Original-PNG erzeugt"))
                origin=field("object-image-origin").input_value()
                assert "kein Liveaufruf" in origin and origin.endswith(sha256(data[0]).hexdigest())
                expect(p.locator("#object-image-crop input[type=checkbox]")).to_be_checked() if crop else expect(p.locator("#object-image-crop input[type=checkbox]")).not_to_be_checked()
                expect(p.locator("#object-image-bind input[type=checkbox]")).to_be_checked()
                if mask:fill("object-image-polygons",mask)
                new_story=bind_object_images(story,want,name,obj,data,origin)
                ref=parse_story_document(new_story).assets[-1]
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{int(base)+int(bool(file))} Bildzustände auf gemeinsamer Fläche geprüft"))
            if file:expect(field("object-image-approval")).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*"+ref.digest))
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
        def ambience():
            nonlocal raw
            panel=p.locator("#room-ambience")
            if not p.locator("#room-ambience-load").is_visible():panel.locator("button").first.press("Enter")
            click("room-ambience-load");expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
            select(p,"room-ambience-source","ChartArchive: ChartArchiveScore")
            picker=panel.locator("#room-ambience-targets");picker.get_by_role("combobox").click()
            picker.get_by_role("option",name=M,exact=True).click()
            fill("room-ambience-suffix","Score");fill("room-ambience-name","Vaters Meridiankammer")
            click("room-ambience-review");expect(field("room-ambience-summary")).to_have_value(re.compile(f"{M}: {M}Score"))
            click("room-ambience-adopt");expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
            raw=prepare_room_ambience(raw,"ChartArchive|ChartArchiveScore",[M],"Score","Vaters Meridiankammer",False).project
        try:
            open_project(source)
            select_studio_tab(p,"KI-Story-Regie")
            p.get_by_text("Für andere KI-Anbieter: JSON-Operationen importieren",exact=True).click()
            p.get_by_role("textbox",name="Deklarative Operations-JSON").fill(outline)
            p.get_by_role("button",name="JSON-Vorschlag deterministisch prüfen").click()
            result=p.locator("#story-ai-result textarea")
            expect(result).to_have_value(re.compile("Noch nichts übernommen"))
            for label,key in labels:p.locator("#story-ai-selection").get_by_role("checkbox",name=label,exact=True).check()
            p.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN"))
            p.get_by_role("button",name="Geprüfte Auswahl übernehmen").click()
            expect(result).to_have_value("Auswahl übernommen.")
            select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
            expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
            story,raw=new_story,new_raw;save("meridian-story")
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
            background();layout();save("meridian-room")
            object_art(M,BACK,(48,0,88,120),True)
            approach(M,BACK,(92,132));exit_pos(M,BACK,48,0,(110,132))
            object_art(M,LENS,(496,96,24,16),False,"polaris-lens.png",True)
            approach(M,LENS,(508,132));save("meridian-lens")
            open_project(path);select_studio_tab(p,"Native Interaktionsabläufe")
            object_art(A,FWD,(64,16,80,112),True,"meridian-cabinet-open.png",False,"3,3; 77,3; 77,109; 3,109")
            approach(A,FWD,(104,132));exit_pos(A,FWD,64,16,(92,132))
            ambience();save("das-letzte-sternzeichen")
            final=path
            desktop=out/"das-letzte-sternzeichen.zip"
            download(p,"native-game-export-button","native-game-export-file",desktop)
            open_project(final,430);select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"studio-project-save","studio-project-download",out/"mobile.studio.json")
            assert (out/"mobile.studio.json").read_bytes()==final.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",out/"mobile.zip")
            assert desktop.read_bytes()==(out/"mobile.zip").read_bytes()
            with ZipFile(desktop) as z:
                assert parse_document(z.read("project.json").decode())==parse_document(raw)
            actual=parse_document(raw)
            assert actual.classic_presentation==old.classic_presentation
            assert all(a in parse_story_document(story).assets for a in parse_story_document(new_story).assets)
            assert actual.actors==old.actors and actual.costumes==old.costumes
            assert actual.dialogue_voice_cues==old.dialogue_voice_cues and actual.dialogue_animation_cues==old.dialogue_animation_cues
            assert all(c in actual.room_cues for c in old.room_cues)
            assert all(a in actual.sound_assets for a in old.sound_assets)
            for before in old.rooms:
                after=next(r for r in actual.rooms if r.name==before.name)
                assert before.pixels==after.pixels and before.palette==after.palette[:len(before.palette)]
                for h in before.hotspots:
                    retained=next(item for item in after.hotspots if item.id==h.id)
                    if h.id!="DoorLocalAimTelescope":assert h==retained,(before.name,h.id)
            logs=[json.loads(line) for line in calls.read_text().splitlines()]
            assert {x["identity"] for x in logs}=={M,"MeridianRoute",LENS} and len(logs)==3
            report={"passed":True,"project_sha256":sha256(final.read_bytes()).hexdigest(),
                    "game_sha256":sha256(desktop.read_bytes()).hexdigest(),"source_sha256":SOURCE_SHA,
                    "provider_calls":logs,"live_provider":False,"desktop_mobile_zip_equal":True,
                    "prior_assets_preserved":True}
            (out/"meridian-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"meridian-browser-failure.png"),timeout=20000)
            raise
        finally:
            browser.close()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))

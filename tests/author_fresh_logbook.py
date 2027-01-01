"""Extend the real accepted fresh Studio project into the intended logbook rescue."""
from pathlib import Path
from hashlib import sha256
from dataclasses import fields
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import change_puzzle,add_local_puzzle
from adventure_studio.studio_sequences import compose_story_project,author_exit_position
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from gradio_browser_lighthouse import click_image_pixel,visible_preview
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

ROOM,ITEM,PUZZLE,OBJECT="GoalKajute","ItemSchluessel","Logbuch","DoorLocalLogbuch"
SOURCE_ASSET="7d19ee4b5c95ad27fccd7f11a6e0bf4d398decf0bb32484cfae3f5e7f94c6c4b"
ENTRANCE="Die Kajuete ist offen."
ENDING="Das Logbuch ist trocken. Ich habe es rechtzeitig gefunden."
NAME="Vaters Truhe"
DESCRIPTION="Vaters Truhe. Das Schloss sieht aus wie das an der Bootstuer."
BACK="Back2"

def author(source,output,asset,expected_sha):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==expected_sha
    assert sha256(asset.read_bytes()).hexdigest()==SOURCE_ASSET
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    expected_story=change_puzzle(story,"FirstGoal",ENTRANCE,(ITEM,)).story_json
    expected_story=add_local_puzzle(expected_story,ROOM,PUZZLE,NAME,DESCRIPTION,ENDING,ITEM,True).story_json
    expected_raw=compose_story_project(expected_story,raw)
    expected_raw=prepare_full_object_artwork(expected_raw,ROOM,OBJECT,144,24,88,80,True,(asset.read_bytes(),)).project
    expected_raw=prepare_full_object_artwork(expected_raw,ROOM,BACK,72,64,32,48,True,()).project
    expected_raw=author_exit_position(expected_raw,ROOM,BACK,72,64,arrival_position=(72,125))
    for key,number,point in ((OBJECT,1,(188,122)),(OBJECT,2,(188,122)),(BACK,1,(86,122))):
        expected_raw=set_object_image_walk_point(expected_raw,ROOM,key,number,point)
    expected=parse_document(expected_raw)
    actual=output/"die-letzte-nachtwache.studio.json"
    game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        def confirm(button,preview_marker):
            button.click()
            expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU[\\s\\S]*"+re.escape(preview_marker)))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN[\\s\\S]*"+re.escape(preview_marker)))
        def room(name):
            select(p,"native-room",name);expect(field("native-workspace-context")).to_have_value(name)
        try:
            open_project(source);select_studio_tab(p,"Rätsel")
            p.get_by_role("combobox",name="Rätsel",exact=True).click()
            p.get_by_role("option",name=re.compile("Das Logbuch ist gerettet")).click()
            title=p.get_by_role("textbox",name="Rätseltitel",exact=True)
            expect(title).to_have_value("Das Logbuch ist gerettet.")
            title.fill(ENTRANCE)
            confirm(p.get_by_role("button",name="Rätseländerung prüfen",exact=True),"geändert: puzzle FirstGoal")
            panel=p.locator("#story-new-local-puzzle");panel.locator("button").first.press("Enter")
            select(p,"story-local-puzzle-room","Kajute")
            fill("story-local-puzzle-id",PUZZLE);fill("story-local-puzzle-name",NAME)
            fill("story-local-puzzle-description",DESCRIPTION);fill("story-local-puzzle-title",ENDING)
            select(p,"story-local-puzzle-key","Schluessel (Kai)")
            p.locator("#story-local-puzzle-final input[type=checkbox]").check()
            confirm(p.locator("#story-local-puzzle-preview"),"Spielziel geändert: FirstGoal → Logbuch")
            select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
            expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
            intermediate=output/"nachtwache-new-goal-authoring.studio.json"
            download(p,"studio-project-save","studio-project-download",intermediate)
            ss,rr=parse_studio_project(intermediate.read_text())
            assert ss==expected_story and parse_document(rr)==parse_document(compose_story_project(expected_story,raw))
            print("Actual new local goal saved; authored passage preserved.",flush=True)
            open_project(intermediate);select_studio_tab(p,"Native Interaktionsabläufe")
            room(ROOM);select(p,"native-hotspot",OBJECT)
            panel=p.locator("#full-object-art");panel.locator("button").first.press("Enter")
            click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{ROOM} / {OBJECT}")
            for name,v in (("x",144),("y",24),("width",88),("height",80)):fill("full-object-art-"+name,v)
            p.locator("#full-object-art-base input").set_checked(True)
            p.locator("#full-object-art-files input[type=file]").set_input_files(str(asset))
            click("full-object-art-review");expect(field("full-object-art-status")).to_have_value(re.compile("^2 Bildzustände auf gemeinsamer Fläche geprüft"))
            p.locator("#full-object-art-preview").screenshot(path=str(output/"logbuch-truhe-studio.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            # Make the newly reachable return doorway match the actual painted cabin.
            select(p,"native-hotspot",BACK)
            click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{ROOM} / {BACK}")
            for name,v in (("x",72),("y",64),("width",32),("height",48)):fill("full-object-art-"+name,v)
            p.locator("#full-object-art-base input").set_checked(True)
            click("full-object-art-review");expect(field("full-object-art-status")).to_have_value(re.compile("^1 Bildzustände auf gemeinsamer Fläche geprüft"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            click("native-position-reload");expect(field("native-position-context")).to_have_value(f"Entwurf geladen – {ROOM} / {BACK}: 72,64")
            fill("native-arrival-x",72);fill("native-arrival-y",125)
            fill("native-exit-x",72);fill("native-exit-y",64)
            click("native-exit-save");expect(field("native-project-report")).to_have_value(f"Raumausgang {BACK} für {ROOM} gespeichert")
            for key,number,point in ((OBJECT,1,(188,122)),(OBJECT,2,(188,122)),(BACK,1,(86,122))):
                select(p,"native-hotspot",key)
                select(p,"native-object-walk-image",f"Bild {number}")
                view=visible_preview(p,"native-object-walk-preview")
                p.wait_for_function("document.querySelector('#native-object-walk-preview img')?.naturalWidth === 320")
                click_image_pixel(p,view,*point)
                expect(field("native-object-walk-point")).to_have_value(f"Bild {number}: {point[0]}, {point[1]}")
            download(p,"studio-project-save","studio-project-download",actual)
            ss,rr=parse_studio_project(actual.read_text());new=parse_document(rr)
            assert ss==expected_story
            if new!=expected:
                print("Unexpected native fields:",[f.name for f in fields(new) if getattr(new,f.name)!=getattr(expected,f.name)],flush=True)
                raise AssertionError("Actual browser authoring differs from reviewed story and original chest states.")
            assert (new.actors,new.costumes,new.sound_assets,new.room_cues,new.dialogue_voice_cues)==(old.actors,old.costumes,old.sound_assets,old.room_cues,old.dialogue_voice_cues)
            before=next(h for r in old.rooms if r.name=="StartKai" for h in r.hotspots if h.id=="Door")
            after=next(h for r in new.rooms if r.name=="StartKai" for h in r.hotspots if h.id=="Door")
            assert (before.x,before.y,before.arrival_position,before.sprite_pixels,before.open_sprite_pixels)==(after.x,after.y,after.arrival_position,after.sprite_pixels,after.open_sprite_pixels)
            chest=next(h for r in new.rooms if r.name==ROOM for h in r.hotspots if h.id==OBJECT)
            assert chest.authored_image_bounds and chest.sprite_pixels!=chest.open_sprite_pixels
            print("Original closed/open chest authored; original actors, audio, entrance and conversations intact.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(actual,430);select_studio_tab(p,"Native Interaktionsabläufe")
            room(ROOM);select(p,"native-hotspot",OBJECT)
            p.locator("#full-object-art button").first.press("Enter")
            click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{ROOM} / {OBJECT}")
            for name,v in (("x",144),("y",24),("width",88),("height",80)):expect(field("full-object-art-"+name)).to_have_value(str(v))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Exact new logbook chapter desktop/mobile exports identical.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])

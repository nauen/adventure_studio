"""Stage Jonas entering from the right doorway and walking to the archive desk."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import move_actor
from gradio_browser_lighthouse import visible_preview,click_image_pixel
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
from playwright.sync_api import expect,sync_playwright
from dataclasses import replace
import re,sys

SOURCE_SHA="fd4e06642bac56b8f5a1b474c882f5ccd8307a2f5ca5ef09c99f3bcf242bf09f"
A="ChartArchive";ACTOR="SpeakerJonas";COSTUME="JonasOriginal"
def author(src,out):
    assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(src.read_text());old=parse_document(raw)
    assert len(old.rooms)==4 and all(room.authored_background for room in old.rooms)
    assert old.ego_costume=="MaraOriginal" and len(next(c for c in old.costumes if c.name==COSTUME).frames)==28
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def click(id_):p.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
        def save(path,want):
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and path.read_text()==canonical_studio_project(story,want)
            assert parse_document(rr)==parse_document(want)
            print("Actual canonical Studio actor checkpoint:",path.name,sha256(path.read_bytes()).hexdigest(),flush=True)
            return rr
        try:
            open_project(src)
            select(p,"native-room",A)
            expect(field("native-workspace-context")).to_have_value(A)
            select(p,"native-placement-actor",ACTOR)
            expect(field("native-placement-room")).to_have_value(A)
            expect(field("native-placement-x")).to_have_value("236")
            expect(field("native-placement-y")).to_have_value("132")
            select(p,"native-placement-direction","W")
            view=visible_preview(p,"native-placement-preview")
            p.wait_for_function("document.querySelector('#native-placement-preview img')?.naturalWidth === 320")
            click_image_pixel(p,view,292,132)
            expect(field("native-placement-x")).to_have_value("292")
            expect(field("native-placement-y")).to_have_value("132")
            expect(field("native-placement-direction")).to_have_value("W")
            p.locator("#native-placement-preview").screenshot(path=str(out/"jonas-positionsentwurf.png"))
            click("native-placement-save")
            summary=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(summary).to_have_value(re.compile(r"SpeakerJonas: JonasOriginal in ChartArchive bei \(292, 132\), W → Talk: Jonas"))
            final=out/"das-letzte-sternzeichen.studio.json"
            raw=save(final,move_actor(raw,ACTOR,A,292,132,"W"))
            new=parse_document(raw)
            assert replace(new,actors=old.actors)==old
            assert tuple(a for a in new.actors if a.id!=ACTOR)==tuple(a for a in old.actors if a.id!=ACTOR)
            assert next(a for a in new.actors if a.id==ACTOR)==replace(next(a for a in old.actors if a.id==ACTOR),x=292)
            open_project(final)
            expect(p.get_by_role("textbox",name="Actors im Projekt",exact=True)).to_have_value(re.compile("Talk: Jonas"))
            copy=out/"reopened-sternzeichen-media.studio.json"
            download(p,"studio-project-save","studio-project-download",copy)
            assert final.read_bytes()==copy.read_bytes()
            game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Actual doorway entrance and all original media, voices, cues retained; mobile and desktop export identical.",sha256(game.read_bytes()).hexdigest(),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

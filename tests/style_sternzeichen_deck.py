"""Apply the already authored night action-bar palette to the new storm terrace."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import save_room_cue,edit_room_cue_action,ROOM_COLOR_KIND
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
from playwright.sync_api import expect,sync_playwright
from dataclasses import replace
import re,sys

SOURCE_SHA="e5a258f2d11c610d14bf4a62cdb1fb18b3099e3e4a972c75a443d1f84c536eb0"
A="WeatherDeck";COSTUME="JonasOriginal"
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
            profile=next(c for c in old.room_cues if c.room=="ChartArchive" and c.label=="Nachtpalette der Bedienleiste")
            assert len(profile.steps)==5 and not any(c.room==A and c.label==profile.label for c in old.room_cues)
            open_project(src)
            select(p,"native-room",A);expect(field("native-workspace-context")).to_have_value(A)
            panel=p.locator("#room-cue-editor")
            def fill(id_,v):
                f=field(id_);f.fill(str(v));f.press("Tab")
            panel.get_by_role("button",name="Neuer Ablauf",exact=True).click()
            expect(field("room-cue-name")).to_have_value("")
            fill("room-cue-name",profile.label)
            p.locator("#room-cue-trigger").get_by_role("radio",name="Beim Betreten").check()
            click("room-cue-save");expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
            raw,cid=save_room_cue(raw,A,None,profile.label,start_on_entry=True)
            select(p,"room-cue-action",ROOM_COLOR_KIND)
            for count,step in enumerate(profile.steps,1):
                expect(field("room-cue-value")).to_be_visible()
                expect(field("room-cue-color")).to_be_visible()
                hexvalue="#"+bytes(step.rgb).hex()
                fill("room-cue-value",step.index);fill("room-cue-color",hexvalue)
                click("room-cue-add");expect(field("room-cue-status")).to_have_value(f"Aktionen gespeichert: {count} {'Schritt' if count==1 else 'Schritte'}.")
                raw=edit_room_cue_action(raw,A,cid,"steps","append",kind=ROOM_COLOR_KIND,amount=step.index,subtitle=hexvalue)
            final=out/"das-letzte-sternzeichen.studio.json"
            raw=save(final,raw)
            new=parse_document(raw)
            assert replace(new,room_cues=old.room_cues)==old
            actual=next(c for c in new.room_cues if c.room==A and c.label==profile.label)
            assert actual.steps==profile.steps and actual.start_on_entry
            assert tuple(c for c in new.room_cues if c!=actual)==old.room_cues
            field("room-cue-status").scroll_into_view_if_needed()
            p.screenshot(path=str(out/"wettersteg-bedienleistenfarben.png"))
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
            print("Actual deck receives matching action-bar color profile and preserves all previous media, voices and cues; mobile and desktop export identical.",sha256(game.read_bytes()).hexdigest(),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

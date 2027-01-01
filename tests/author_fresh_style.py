"""Apply the proven Lighthouse night action-bar colors through regular Studio cues."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import save_room_cue,edit_room_cue_action
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE="0036e6218541514933b6270e1501dc5eb0da7f80bb0596f35217c19fae094d93"
START_STYLE="20190e3f91cd2c7b34ef02cb0f018cff9427ce1873d6bc5cda86ee74fba38c80"
NAME="Nachtpalette der Bedienleiste"
COLORS=((0,"#202a33"),(6,"#f3dbb7"),(7,"#c5b394"),(11,"#ffe2a6"),(15,"#f3dbb7"))

def author(source,output):
    digest=sha256(source.read_bytes()).hexdigest()
    assert digest in (SOURCE,START_STYLE)
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text());prior=parse_document(raw)
    rooms=("StartKai","GoalKajute") if digest==SOURCE else ("GoalKajute",)
    if digest==START_STYLE:
        [cue]=[c for c in prior.room_cues if c.label==NAME]
        assert cue.room=="StartKai" and cue.start_on_entry and len(cue.steps)==5
        assert tuple((step.index, f"#{step.red:02x}{step.green:02x}{step.blue:02x}") for step in cue.steps)==COLORS
    target=output/"die-letzte-nachtwache.studio.json";game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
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
            select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(source)
            for room in rooms:
                select(p,"native-room",room);expect(field("native-workspace-context")).to_have_value(room)
                editor=p.locator("#room-cue-editor")
                # The initial empty form is not a completion signal for a
                # queued New action. Load the known existing cue, then observe
                # both the real deselection and its cleared name.
                select(p,"room-cue-select","Nachtwache beim Verlassen aus")
                expect(field("room-cue-name")).to_have_value("Nachtwache beim Verlassen aus")
                editor.get_by_role("button",name="Neuer Ablauf",exact=True).click()
                expect(field("room-cue-name")).to_have_value("")
                expect(field("room-cue-select")).to_have_value("")
                fill("room-cue-name",NAME)
                editor.get_by_role("radio",name="Beim Betreten",exact=True).check()
                expect(field("room-cue-name")).to_have_value(NAME)
                expect(field("room-cue-select")).to_have_value("")
                click("room-cue-save")
                expect(field("room-cue-status")).to_have_value("Hintergrundablauf gespeichert.")
                wanted,cue=save_room_cue(raw,room,None,NAME,start_on_entry=True,scope="room")
                raw=wanted
                expect(field("room-cue-select")).to_have_value(NAME)
                for n,(index,color) in enumerate(COLORS,1):
                    select(p,"room-cue-action","Raumfarbe setzen")
                    expect(field("room-cue-color")).to_be_visible()
                    fill("room-cue-value",index);fill("room-cue-color",color)
                    click("room-cue-add");expect(field("room-cue-status")).to_have_value(f"Aktionen gespeichert: {n} {'Schritt' if n==1 else 'Schritte'}.")
                    raw=edit_room_cue_action(raw,room,cue,"steps","append",kind="Raumfarbe setzen",amount=index,subtitle=color)
                # Persist the actual author checkpoint before any ancillary
                # evidence capture. The stock game is the visual witness.
                actual=output/f"nachtwache-stil-{room}-authoring.studio.json"
                download(p,"studio-project-save","studio-project-download",actual)
                ss,rr=parse_studio_project(actual.read_text());assert ss==story and parse_document(rr)==parse_document(raw)
                print("Actual original night interface colors stored through Studio:",room,flush=True)
                raw=rr
                open_project(actual)
            target.write_bytes(actual.read_bytes())
            ss,rr=parse_studio_project(target.read_text());new=parse_document(rr)
            assert ss==story and replace(new,room_cues=prior.room_cues)==prior
            assert len(new.room_cues)==len(prior.room_cues)+len(rooms)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(target,430);download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as f:assert parse_document(f.read("project.json").decode())==new
            print("Styled exact normal Studio export; original art, sound, voice and story unchanged; desktop/mobile identical.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

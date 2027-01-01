"""Fix a real native overlap found in #1068 without re-authoring the game.

The authored cooling control used eight extra rows which drew over half
the independent coolant pickup. Crop only the control's lower background
strip; use normal full-object artwork authoring to retain the actual
control walk point, puzzle and pickup. Save/reopen/desktop/mobile export.
"""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_sequences import compose_story_project
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_HASH="4810035f800ac111e0e7df9c10440b4ff2c09bf50ab57e2d97082bfe41dc9dc8"
ART=Path(__file__).resolve().parents[1]/"examples/station_chapter/authoring-art/coolingpanel-state-1.png"
ROOM="Reactor";OBJ="CoolingPanel"

def repair(source,output):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    expected=prepare_full_object_artwork(raw,ROOM,OBJ,216,48,40,32,False,(ART.read_bytes(),)).project
    final=parse_document(compose_story_project(story,expected))
    oldroom=next(r for r in original.rooms if r.name==ROOM);room=next(r for r in final.rooms if r.name==ROOM)
    old=next(h for h in oldroom.hotspots if h.id==OBJ);changed=next(h for h in room.hotspots if h.id==OBJ)
    coolant=next(h for h in room.hotspots if h.id=="Coolant")
    assert old.y+old.height>coolant.y and changed.y+changed.height==coolant.y
    assert changed.image_walk_points==old.image_walk_points
    assert all(a==b for a,b in zip(oldroom.hotspots,room.hotspots) if a.id!=OBJ)
    assert replace(room,hotspots=oldroom.hotspots)==oldroom
    assert replace(final,rooms=original.rooms)==original
    saved=output/"notfall-station-7.studio.json";desktop=output/"notfall-station-7.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        for width,project,game in ((1440,source,desktop),(430,saved,mobile)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
            def fill(id_,v):
                f=field(id_);f.fill(str(v));f.press("Tab")
            def click(id_):p.locator("#"+id_).click()
            try:
                p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                p.locator("#studio-project-file input[type=file]").set_input_files(str(project))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(p,"Native Interaktionsabläufe")
                select(p,"native-room",ROOM);expect(field("native-workspace-context")).to_have_value(ROOM)
                select(p,"native-hotspot",OBJ);expect(field("native-ego-current")).to_have_value("StationHero")
                if width==1440:
                    p.locator("#full-object-art").locator("button").first.press("Enter")
                    click("full-object-art-load")
                    expect(field("full-object-art-context")).to_have_value(f"{ROOM} / {OBJ}")
                    for axis,value in (("x",216),("y",48),("width",40),("height",32)):fill("full-object-art-"+axis,value)
                    p.locator("#full-object-art-base input[type=checkbox]").set_checked(False)
                    wrapper=p.locator("#full-object-art-files")
                    wrapper.locator("input[type=file]").set_input_files(str(ART))
                    expect(wrapper).to_contain_text(re.compile(r"coolingpanel-state-1\s*\.png"))
                    click("full-object-art-review")
                    expect(field("full-object-art-status")).to_have_value(re.compile("^1 Bildzustände auf gemeinsamer Fläche geprüft"))
                    p.locator("#full-object-art-preview").screenshot(path=str(output/"studio-cooling-panel-clearance.png"))
                    click("full-object-art-adopt")
                    expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
                    download(p,"studio-project-save","studio-project-download",saved)
                    ss,rr=parse_studio_project(saved.read_text())
                    assert ss==story and parse_document(rr)==final
                    print("Only cooling control footprint was changed; all prior art, paths and conditions retained.",flush=True)
                p.locator("#native-workspace-image").screenshot(path=str(output/f"reactor-{width}.png"))
                download(p,"native-game-export-button","native-game-export-file",game)
                with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==final
                print(f"Actual ordinary Studio export {width}px: {sha256(game.read_bytes()).hexdigest()}",flush=True)
            except Exception:
                p.screenshot(path=str(output/f"studio-clearance-{width}-failure.png"),timeout=20000)
                raise
            finally:p.context.close()
        browser.close()
    assert desktop.read_bytes()==mobile.read_bytes(),"Mobile and desktop game exports differ"
    print("Both exports byte-identical.",flush=True)

if __name__=="__main__":repair(*map(Path,sys.argv[1:]))

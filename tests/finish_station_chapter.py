"""Reopen the complete actual Studio authoring checkpoint and export it.

Run 53108699943 saved all four original character sets and all painted
objects, and independently compared the saved project to its authored
reference. The extra redundant save had an identical link, so its
download witness waited for a URL change that never occurred.
This continuation does not reconstruct or modify the saved project.
"""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_HASH="46638280425e2a39b79a3d6d9837af7b658601aca8564159e1c7a9f82e84ae88"
CANDIDATE_HASH="4810035f800ac111e0e7df9c10440b4ff2c09bf50ab57e2d97082bfe41dc9dc8"
ROOMS=("Control","Service","Reactor","Airlock")

def finish(source,candidate,output):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
    assert sha256(candidate.read_bytes()).hexdigest()==CANDIDATE_HASH
    old_story,old_raw=parse_studio_project(source.read_text())
    story,raw=parse_studio_project(candidate.read_text())
    original=parse_document(old_raw);final=parse_document(raw)
    assert final.ego_costume=="StationHero"
    assert [(r.name,r.geometry) for r in final.rooms]==[(r.name,r.geometry) for r in original.rooms]
    assert len(final.interaction_sequences)==len(original.interaction_sequences)==9
    cut=next(q for q in original.interaction_sequences if q.hotspot_id=="EvacuationPanel")
    assert next(q for q in final.interaction_sequences if q.hotspot_id=="EvacuationPanel")==cut
    assert [(a.id,a.costume,a.room,a.talk_hotspot,a.initial_zclip) for a in final.actors]==[
        (a.id,a.costume,a.room,a.talk_hotspot,a.initial_zclip) for a in original.actors]
    assert [(c.name,len(c.frames)) for c in final.costumes if c.name!="DialogueFigure"]==[
        ("StationTechnicianCostume",24),("StationRobotCostume",24),("StationPilotCostume",28),("StationHero",24)]
    saved=output/"notfall-station-7.studio.json"
    desktop=output/"notfall-station-7.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        for width,project,game in ((1440,candidate,desktop),(430,saved,mobile)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
            try:
                p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                p.locator("#studio-project-file input[type=file]").set_input_files(str(project))
                expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(p,"Native Interaktionsabläufe")
                expect(field("native-ego-current")).to_have_value("StationHero")
                if width==1440:
                    download(p,"studio-project-save","studio-project-download",saved)
                    ss,rr=parse_studio_project(saved.read_text())
                    assert ss==story and parse_document(rr)==final
                    print("Exact previously authored project reopened and saved in ordinary Studio.",flush=True)
                for name in ROOMS:
                    select(p,"native-room",name)
                    expect(field("native-workspace-context")).to_have_value(name)
                    p.locator("#native-workspace-image").screenshot(path=str(output/f"room-{name}-{width}.png"))
                download(p,"native-game-export-button","native-game-export-file",game)
                with ZipFile(game) as z:
                    assert parse_document(z.read("project.json").decode())==final
                print(f"Actual ordinary Studio export {width}px: {sha256(game.read_bytes()).hexdigest()}",flush=True)
            except Exception:
                p.screenshot(path=str(output/f"studio-export-{width}-failure.png"),timeout=20000)
                raise
            finally:p.context.close()
        browser.close()
    assert desktop.read_bytes()==mobile.read_bytes(),"Mobile and desktop game exports differ"
    print("Both exports byte-identical; actual authoring retained.",flush=True)

if __name__=="__main__":finish(*map(Path,sys.argv[1:]))

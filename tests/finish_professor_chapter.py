"""Continue the exact ordinary Studio authoring witness at its one failed gate.

The prior browser run (53082962048) created and saved all actual original
paintings, objects, characters, layout, cues and dialogue display, and reopened
the project on mobile. Its two image walk-points remained at the obsolete
fixture position. Do not rebuild its project from Python. Correct precisely
those points through ordinary Studio, and independently compare the entire
result against the original PF06-based authoring reference.
"""
from pathlib import Path
from hashlib import sha256
import os, re, sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from author_professor_chapter import expected_result, ROOMS
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from gradio_browser_lighthouse import click_image_pixel, visible_preview
from studio_browser_tabs import select_studio_tab

SOURCE_HASH="4e12a2831e05d35e85225f65fc23b05a448048ed44dc681b7f9c84c40fb56ee2"
CANDIDATE_HASH="721cc58d18097f8d204a9a35240287d743a6cdee9f0a58f46e31de6437ea0060"
ROOM="Archive"
OBJ="DoorLocalCompareArchive"
POINT=(123,100)

def finish(source,candidate,output):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_HASH
    assert sha256(candidate.read_bytes()).hexdigest()==CANDIDATE_HASH
    old_story,old_raw=parse_studio_project(source.read_text())
    actual_story,actual_raw=parse_studio_project(candidate.read_text())
    expected_story,expected,_=expected_result(old_story,old_raw)
    assert actual_story==expected_story
    old=next(h for r in parse_document(actual_raw).rooms if r.name==ROOM for h in r.hotspots if h.id==OBJ)
    assert (old.x,old.y,old.width,old.height)==(116,88,24,24)
    assert old.image_walk_points==((1,-92,12),(2,-92,12))
    check=actual_raw
    for number in (1,2):
        check=set_object_image_walk_point(check,ROOM,OBJ,number,POINT)
    # This calculation establishes that all other authored data is already
    # correct. It is never written to a deliverable or imported into Studio.
    assert parse_document(check)==expected
    target=output/"der-verschwundene-professor.studio.json"
    desktop=output/"der-verschwundene-professor.zip"
    mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project,game in ((1440,candidate,desktop),(430,target,mobile)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(project))
            def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
            expect(field("native-ego-current")).to_have_value("IdaFalk")
            select(p,"native-room",ROOM)
            expect(field("native-workspace-context")).to_have_value(ROOM)
            select(p,"native-hotspot",OBJ)
            try:
                # The normal position form now discloses the actual saved
                # area; the click-point editor sets the two existing states
                # without moving the painted image footprint.
                p.locator("#native-position-reload").click()
                expect(field("native-position-context")).to_have_value(
                    f"Entwurf geladen – {ROOM} / {OBJ}: 116,88")
                for number in (1,2):
                    select(p,"native-object-walk-image",f"Bild {number}")
                    position=field("native-object-walk-point")
                    expect(position).to_have_value(f"Bild {number}: {'24, 100' if width==1440 else '123, 100'}")
                    # Gradio renders this long-form preview lazily. Scroll the
                    # actual block into view before waiting for its image.
                    image=visible_preview(p,"native-object-walk-preview")
                    p.wait_for_function(
                        "document.querySelector('#native-object-walk-preview img')?.naturalWidth === 320")
                    if width==1440:
                        click_image_pixel(p,image,*POINT)
                        expect(field("native-project-report")).to_have_value("Anlaufpunkt übernommen.")
                        expect(position).to_have_value(f"Bild {number}: 123, 100")
                    p.locator("#native-object-walk-preview").screenshot(path=str(output/f"autoren-anlaufpunkt-{width}-{number}.png"))
                if width==1440:
                    download(p,"studio-project-save","studio-project-download",target)
                    stored_story,stored_raw=parse_studio_project(target.read_text())
                    assert stored_story==expected_story and parse_document(stored_raw)==expected
                    print("All ordinary Studio-authored assets and interactions now match the full independent reference.",flush=True)
                download(p,"native-game-export-button","native-game-export-file",game)
            except Exception:
                p.screenshot(path=str(output/f"author-{width}-failure.png"),timeout=20000)
                raise
            finally:
                p.context.close()
        browser.close()
    assert desktop.read_bytes()==mobile.read_bytes()
    print("Exact desktop/mobile stock export match:",sha256(desktop.read_bytes()).hexdigest(),flush=True)
    print("Exact saved Studio project:",sha256(target.read_bytes()).hexdigest(),flush=True)

if __name__=="__main__":finish(*map(Path,sys.argv[1:]))

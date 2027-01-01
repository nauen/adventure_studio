"""Preserve the accepted authoring work; place the figure beside the small chart."""
import sys
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from gradio_browser_lighthouse import click_image_pixel,visible_preview
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE="6d0c4b956d69e8d1f1c36c9912203b874ebd0d86249e85f044e9191a6aeacb48"
ROOM,OBJ="StartKai","DoorLocalHafenkarte"
POINT=(132,126)

def author(source,output):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    story,raw=parse_studio_project(source.read_text())
    expected=raw
    for number in (1,2):
        expected=set_object_image_walk_point(expected,ROOM,OBJ,number,POINT)
    expected_model=parse_document(expected)
    output.mkdir(parents=True,exist_ok=True)
    target=output/"die-letzte-nachtwache.studio.json";game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        for width,src,out in ((1440,source,game),(430,target,mobile)):
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            try:
                p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                p.locator("#studio-project-file input[type=file]").set_input_files(str(src))
                expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(p,"Native Interaktionsabläufe")
                select(p,"native-room",ROOM)
                expect(p.locator("#native-workspace-context :is(input,textarea)").first).to_have_value(ROOM)
                select(p,"native-hotspot",OBJ)
                for number in (1,2):
                    select(p,"native-object-walk-image",f"Bild {number}")
                    view=visible_preview(p,"native-object-walk-preview")
                    p.wait_for_function("document.querySelector('#native-object-walk-preview img')?.naturalWidth === 640")
                    if width==1440:click_image_pixel(p,view,*POINT)
                    expect(p.locator("#native-object-walk-point :is(input,textarea)").first).to_have_value(f"Bild {number}: {POINT[0]}, {POINT[1]}")
                if width==1440:
                    p.locator("#native-object-walk-preview").screenshot(path=str(output/"hafenkarte-anlaufpunkt.png"))
                    download(p,"studio-project-save","studio-project-download",target)
                    updated,native=parse_studio_project(target.read_text())
                    assert updated==story and parse_document(native)==expected_model
                download(p,"native-game-export-button","native-game-export-file",out)
                with ZipFile(out) as f:assert parse_document(f.read("project.json").decode())==expected_model
            except BaseException:
                p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
                raise
            finally:p.context.close()
        browser.close()
    assert game.read_bytes()==mobile.read_bytes()
    print("Exact story and all previous artwork/cues retained, actual chart approach moved beside its art; mobile/desktop exports identical.",flush=True)

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

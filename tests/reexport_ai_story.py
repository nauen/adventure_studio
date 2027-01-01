"""Reopen the exact authored project after the native default transition correction."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
import sys

SOURCE="1e32c73ff08f77fde88543ade23fb188ee2bb91699b4122115b092c3efce7f1c"

def author(source,output):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text());model=parse_document(raw)
    target=output/"funkwache.studio.json";game=output/"funkwache.zip";mobile=output/"mobil.zip"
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
                if width==1440:
                    download(p,"studio-project-save","studio-project-download",target)
                    assert target.read_bytes()==source.read_bytes()
                download(p,"native-game-export-button","native-game-export-file",out)
                with ZipFile(out) as f:assert parse_document(f.read("project.json").decode())==model
            finally:p.context.close()
        browser.close()
    assert game.read_bytes()==mobile.read_bytes()
    print("Exact authored Studio project retained and reexported on desktop/mobile after the default transition correction.",flush=True)

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

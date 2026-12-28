"""Fit and replace the actual original Lighthouse hero in normal Studio."""
from pathlib import Path
import os
import sys
import re
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_hero_sheet import prepare_hero_sheet
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

ROOT=Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter"
WALK=ROOT/"mara-walk-original.png"
TALK=ROOT/"mara-talk-original.png"

def author(source,output):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    expected=prepare_hero_sheet(raw,"MaraVoss",WALK.read_bytes(),TALK.read_bytes(),30,44)
    target=output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,target)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,"Native Interaktionsabläufe")
            select(page,"native-costume-select","MaraVoss")
            if width==1440:
                panel=page.locator("#hero-sheet")
                panel.locator("button").first.press("Enter")
                panel.locator("#hero-sheet-load").click()
                expect(panel.locator("#hero-sheet-context textarea, #hero-sheet-context input").first).to_have_value("MaraVoss")
                expect(panel.locator("#hero-sheet-width input")).to_have_value("30")
                expect(panel.locator("#hero-sheet-height input")).to_have_value("44")
                for name,path in (("walk",WALK),("talk",TALK)):
                    uploader=panel.locator(f"#hero-sheet-{name}")
                    uploader.locator("input[type=file]").set_input_files(str(path))
                    expect(uploader).to_contain_text(path.name)
                panel.locator("#hero-sheet-review").click()
                status=panel.locator("#hero-sheet-summary textarea, #hero-sheet-summary input").first
                expect(status).to_have_value(f"24 Posen · vier Richtungen · {expected.colors} deckende native Farben. Noch nicht übernommen.")
                expect(panel.locator("#hero-sheet-preview img").first).to_be_visible()
                panel.locator("#hero-sheet-preview").screenshot(path=str(output/"autoren-mara-neue-figur.png"))
                panel.locator("#hero-sheet-adopt").click()
                expect(status).to_have_value("Spielfigur übernommen.")
                download(page,"studio-project-save","studio-project-download",target)
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    s,n=parse_studio_project(target.read_text())
    final=parse_document(n)
    assert s==story and final==parse_document(expected.project)
    assert final.rooms==original.rooms and final.room_cues==original.room_cues and final.actors==original.actors
    assert final.interaction_sequences==original.interaction_sequences and final.sound_assets==original.sound_assets
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

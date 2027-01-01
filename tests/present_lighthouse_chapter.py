"""Author the actual chapter's startup menu and ferry shot in the normal Studio."""
from dataclasses import replace
from pathlib import Path
import os
import re
import sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_verb_presentation import GERMAN_CLASSIC_ACTION_NAMES, CLASSIC_ACTION_NAMES
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND, import_screen_overlay
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

ROOT=Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter"
SHOT=ROOT/"rote-rinne.png"
TARGET="LanternRoom / SignalLever / Push [wenn LightSwitch=2] AND SignalLever == 2"
STEP=f"10. {SCREEN_OVERLAY_KIND}: rote-rinne.png, 6 s bei (0, 0)"
ORDER=("Give","PickUp","Use","Open","LookAt","Push","Close","TalkTo","Pull","WalkTo")

def author(source, output):
    output.mkdir(parents=True,exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    scene = next(s for s in original.interaction_sequences if s.room=="LanternRoom"
                 and s.hotspot_id=="SignalLever" and s.verb=="Push"
                 and s.condition_second_value==2)
    assert scene.steps[9] == import_screen_overlay(SHOT,0,0,6)
    labels = tuple((verb,GERMAN_CLASSIC_ACTION_NAMES[verb]) for verb in ORDER)
    saved=output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,saved)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,"Projektübersicht")
            panel=page.locator("#studio-classic-actions")
            panel.locator("button").first.press("Enter")
            status=panel.locator("#studio-classic-status textarea, #studio-classic-status input").first
            panel.get_by_role("button",name="Gespeicherte Beschriftungen laden").click()
            expect(status).to_have_value("Gespeicherte Beschriftungen geladen.")
            if width==1440:
                expect(panel.locator("#classic-action-Give textarea, #classic-action-Give input").first).to_have_value(CLASSIC_ACTION_NAMES["Give"])
                panel.get_by_role("button",name="Deutsche Kurzbeschriftungen").click()
                expect(status).to_have_value("Vorlage geladen. Noch nicht gespeichert.")
            for verb,label in labels:
                expect(panel.locator(f"#classic-action-{verb} textarea, #classic-action-{verb} input").first).to_have_value(label)
            if width==1440:
                panel.get_by_role("button",name="Startbeschriftungen übernehmen").click()
                expect(status).to_have_value("Startbeschriftungen gespeichert.")
            panel.screenshot(path=str(output/f"autoren-aktionsleiste-{width}.png"))
            select_studio_tab(page,"Native Interaktionsabläufe")
            select(page,"native-condition-sequence",TARGET)
            select(page,"native-action-step-pick",STEP)
            expect(page.locator("#native-overlay-name :is(input,textarea)")).to_have_value("rote-rinne.png")
            if width==1440:
                page.locator("#native-overlay-file input[type=file]").set_input_files(str(SHOT))
                expect(page.locator("#native-overlay-file")).to_contain_text(SHOT.name)
                page.locator("#native-action-replace").click()
                expect(page.locator("#native-action-steps textarea")).to_have_value(re.compile("rote-rinne.png, 6 s bei \\(0, 0\\)"))
                download(page,"studio-project-save","studio-project-download",saved)
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    s,n=parse_studio_project(saved.read_text())
    final=parse_document(n)
    assert s==story and final==replace(original,classic_action_labels=labels)
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

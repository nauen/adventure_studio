"""Repaint Fenna's complete existing acting through normal Studio authoring."""
from pathlib import Path
import os
import sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_costume_skin import prepare_costume_skin
from adventure_studio.studio_costume_skin_controls import format_skin_mapping
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

ROOT=Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter"
STAND=ROOT/"fenna-stand-original.png"
GESTURES=ROOT/"fenna-gestures-original.png"

def author_mapping():
    rows=[]
    for i,identity in enumerate(("Pose0","ETalk","W0","WTalk","S0","STalk","N0","NTalk")):
        rows.append([identity,"Stand/Sprechen",i+1,False])
    for i,identity in enumerate(("watch0","watch0M","watch1","watch1M","note0","note0M","note1","note1M")):
        rows.append([identity,"Gesten",i+1,False])
    for prefix,flip in (("key",False),("Ekey",True)):
        for i,cell in enumerate((9,9,10,10,11,12)):
            rows.append([prefix+str(i//2)+("M" if i%2 else ""),"Gesten",cell,flip])
    for i,cell in enumerate((13,13,14,14,15,16)):
        rows.append(["release"+str(i//2)+("M" if i%2 else ""),"Gesten",cell,False])
    return rows

def author(source,output):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    mapping=author_mapping()
    expected=prepare_costume_skin(raw,"Fenna",STAND.read_bytes(),GESTURES.read_bytes(),mapping)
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
            select(page,"native-costume-select","Fenna")
            if width==1440:
                panel=page.locator("#costume-skin")
                panel.locator("button").first.press("Enter")
                panel.locator("#costume-skin-load").click()
                expect(panel.locator("#costume-skin-context textarea, #costume-skin-context input").first).to_have_value("Fenna")
                for name,path in (("stand",STAND),("gestures",GESTURES)):
                    uploader=panel.locator(f"#costume-skin-{name}")
                    uploader.locator("input[type=file]").set_input_files(str(path))
                    expect(uploader).to_contain_text(path.name)
                expect(panel.locator("#costume-skin-stand-preview img").first).to_be_visible()
                expect(panel.locator("#costume-skin-gesture-preview img").first).to_be_visible()
                panel.locator("#costume-skin-gesture-preview").screenshot(path=str(output/"autoren-fenna-nummerierte-gesten.png"))
                panel.locator("#costume-skin-mapping textarea").fill(format_skin_mapping(mapping))
                panel.locator("#costume-skin-review").click()
                status=panel.locator("#costume-skin-summary textarea, #costume-skin-summary input").first
                expect(status).to_have_value(f"{expected.count} Posen · {expected.colors} deckende native Farben, davon {expected.reused} bereits vorhandene Farben. Animationsabläufe unverändert. Noch nicht übernommen.")
                expect(panel.locator("#costume-skin-preview img").first).to_be_visible()
                panel.locator("#costume-skin-preview").screenshot(path=str(output/"autoren-fenna-neue-figur.png"))
                panel.locator("#costume-skin-adopt").click()
                expect(status).to_have_value("Figur übernommen.")
                download(page,"studio-project-save","studio-project-download",target)
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    s,n=parse_studio_project(target.read_text())
    final=parse_document(n);new=next(c for c in final.costumes if c.name=="Fenna");old=next(c for c in original.costumes if c.name=="Fenna")
    assert s==story and final==parse_document(expected.project)
    assert final.rooms==original.rooms and final.room_cues==original.room_cues and final.actors==original.actors
    assert final.interaction_sequences==original.interaction_sequences and final.sound_assets==original.sound_assets
    assert new.animations==old.animations and tuple(f.id for f in new.frames)==tuple(f.id for f in old.frames)
    assert final.dialogue_animation_cues==original.dialogue_animation_cues
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

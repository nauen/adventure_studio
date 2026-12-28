"""Author continuous room audio and matching interface colors in the ordinary Studio."""
from pathlib import Path
import os
import sys
import re
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

def author(source,output):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    expected=prepare_room_ambience(raw,"Workshop|WorkshopWache",["BoatCabin"],"Wache","Nachtwache",False)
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
            if width==1440:
                panel=page.locator("#room-ambience")
                panel.locator("button").first.press("Enter")
                panel.locator("#room-ambience-load").click()
                expect(panel.locator("#room-ambience-loaded textarea, #room-ambience-loaded input").first).to_have_value("Räume und Töne geladen.")
                for control,label in (("room-ambience-source","Workshop: WorkshopWache"),("room-ambience-targets","BoatCabin")):
                    field=panel.locator(f"#{control}")
                    field.get_by_role("combobox").click()
                    field.get_by_role("option",name=label,exact=True).click()
                expect(panel.locator("#room-ambience-colors input[type=checkbox]")).not_to_be_checked()
                panel.locator("#room-ambience-review").click()
                status=panel.locator("#room-ambience-summary textarea")
                expect(status).to_have_value("\n".join(expected.descriptions)+"\nNoch nicht übernommen.")
                waveform=panel.get_by_test_id("waveform-Vorhandener Originalton")
                expect(waveform).to_be_visible()
                expect(waveform.locator("audio[src]")).to_have_attribute("src",re.compile("^blob:"))
                expect(waveform.locator("button.play-pause-button")).to_be_enabled()
                panel.screenshot(path=str(output/"autoren-hafenboot-tonkulisse.png"))
                panel.locator("#room-ambience-adopt").click()
                expect(status).to_have_value("Raumkulisse gespeichert.")
                download(page,"studio-project-save","studio-project-download",target)
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    saved_story,saved_raw=parse_studio_project(target.read_text())
    final=parse_document(saved_raw)
    assert saved_story==story and final==parse_document(expected.project)
    assert final.rooms==original.rooms and final.sound_assets[:-1]==original.sound_assets and final.room_cues[:-2]==original.room_cues
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))

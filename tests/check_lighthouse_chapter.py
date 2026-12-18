"""Save/reopen the authored project and download through the normal editor."""
from pathlib import Path
import re
import sys

from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab


def verify(source,output):
    output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,src in ((1440,source),(430,output/'das-geheimnis-des-leuchtturms.studio.json')):
            p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            p.locator('#studio-project-file input[type=file]').set_input_files(str(src))
            expect(p.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            if width==1440:
                download(p,'studio-project-save','studio-project-download',output/'das-geheimnis-des-leuchtturms.studio.json')
            select_studio_tab(p,'Native Interaktionsabläufe')
            expect(p.locator('#native-project-report textarea, #native-project-report input')).to_have_value(
                re.compile('Story, Actors, Costumes und Interaktionen gemeinsam geladen'))
            p.screenshot(path=str(output/f'studio-{width}.png'))
            download(p,'native-game-export-button','native-game-export-file',
                     output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            p.context.close()
        browser.close()
    original=parse_studio_project(source.read_text())
    restored=parse_studio_project((output/'das-geheimnis-des-leuchtturms.studio.json').read_text())
    assert original==restored
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()
    model=parse_document(restored[1])
    assert model.ego_costume=='MaraVoss'
    assert all(r.authored_background and all(h.authored_sprite for h in r.hotspots if h.sprite_pixels)
               for r in model.rooms)
    assert len(next(c for c in model.costumes if c.name=='MaraVoss').frames)==24


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))

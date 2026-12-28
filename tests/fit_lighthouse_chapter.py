"""Fit the actual Lighthouse paintings and pickups by normal Studio authoring."""
from pathlib import Path
import os
import re
import sys

from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_shared_artwork import prepare_shared_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from test_studio_shared_artwork import chapter_sources


def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    inputs = chapter_sources(raw, keep=True)
    baseline = parse_document(raw)
    # Prepare the original PNG inputs, not fitted pixels or a modified Studio project.
    # Palette preparation and adoption happen only through the browser below.
    files = []
    for item in inputs:
        path = output / f'original-{item.room}-{item.object_id or "Hintergrund"}.png'
        path.write_bytes(item.data)
        files.append(path)
    saved = output / 'das-geheimnis-des-leuchtturms.studio.json'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            **({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),
            headless=True, args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width, project in ((1440, source), (430, saved)):
            page = browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,'Native Interaktionsabläufe')
            if width == 1440:
                panel = page.locator('#native-shared-art')
                panel.locator('button').first.press('Enter')
                listing = panel.locator('#native-shared-art-list textarea')
                status = panel.locator('#native-shared-art-status textarea, #native-shared-art-status input').first
                captions = []
                for item, path in zip(inputs, files):
                    select(page,'native-room',item.room)
                    expect(page.locator('#native-workspace-context textarea, #native-workspace-context input').first).to_have_value(item.room)
                    # Room changes refresh the object choices. Pick the actual target
                    # after that refresh; do not rely on an old selection.
                    if item.object_id:
                        select(page,'native-hotspot',item.object_id)
                    panel.locator('#native-shared-art-kind').get_by_role('radio',name='Objektbild' if item.object_id else 'Hintergrund',exact=True).check()
                    panel.locator('#native-shared-art-keep input').set_checked(item.keep_cycle_pixels)
                    panel.locator('#native-shared-art-source input[type=file]').set_input_files(str(path))
                    expect(panel.locator('#native-shared-art-source')).to_contain_text(path.name)
                    panel.locator('#native-shared-art-add').click()
                    captions.append(f'{item.room} / {item.object_id or "Hintergrund"}' + (' IM01' if item.object_id else ''))
                    expect(listing).to_have_value('\n'.join(captions))
                    expect(panel.locator('#native-shared-art-source input[type=file]')).to_be_attached()
                panel.locator('#native-shared-art-review').click()
                expect(status).to_have_value(re.compile(r'4 Bilder, \d+ gemeinsame Kunstfarbplätze\. Farbverlust prüfen\. Noch nicht übernommen\.'))
                page.locator('#native-shared-art-preview').screenshot(path=str(output/'autoren-gemeinsame-farbpalette.png'))
                panel.locator('#native-shared-art-adopt').click()
                expect(status).to_have_value('Bilder übernommen.')
                download(page,'studio-project-save','studio-project-download',saved)
            else:
                select(page,'native-room','Workshop')
                expect(page.locator('#native-workspace-context textarea, #native-workspace-context input').first).to_have_value('Workshop')
                page.locator('#native-room-workspace').locator('#native-workspace-image').screenshot(path=str(output/'autoren-werkstatt-mobil.png'))
            download(page,'native-game-export-button','native-game-export-file',
                     output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            page.context.close()
        browser.close()
    # Verify the normal browser save agrees with the reviewed artwork, and
    # preserve the authored native effects, puzzles, acting and voices.
    stored_story, stored_raw = parse_studio_project(saved.read_text())
    reviewed = prepare_shared_artwork(raw, inputs)
    assert stored_story == story
    assert parse_document(stored_raw) == parse_document(compose_story_project(story, reviewed.project))
    result = parse_document(stored_raw)
    harbor = next(r for r in baseline.rooms if r.name=='Harbor')
    new_harbor = next(r for r in result.rooms if r.name=='Harbor')
    old_bank = next(c for c in harbor.palette_cycles if c.name=='Brandung')
    phase = lambda r: {i:v for i,v in enumerate(r.pixels) if old_bank.first <= v <= old_bank.last}
    assert phase(harbor) and phase(harbor) == phase(new_harbor)
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()


if __name__=='__main__':
    author(*map(Path,sys.argv[1:]))

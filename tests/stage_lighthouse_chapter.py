"""Re-author Fenna's complete seven-action staging block in the ordinary Studio."""
from dataclasses import replace
from pathlib import Path
import os
import sys
import re
from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import _identity, sequence_choices, sequence_steps
from adventure_studio.studio_scene_block import build_staging_step, describe_block, FRAME_WAIT_KIND
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SPECS = [
    ("Sound stoppen", None, None, "HarborWache", None, None),
    ("Sound starten", None, None, "DreiTassen", None, None),
    ("Actor drehen", "SpeakerHarborMaster", None, None, "W", None),
    ("Actor animieren", "SpeakerHarborMaster", "Listen", None, None, None),
    (FRAME_WAIT_KIND, None, None, None, None, 21),
    ("Actor animieren", "SpeakerHarborMaster", "Release", None, None, None),
    (FRAME_WAIT_KIND, None, None, None, None, 26),
]

def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    scene = next(s for s in original.interaction_sequences if s.room=="Harbor" and s.hotspot_id=="ChannelChart" and s.condition_state==1)
    identity = _identity(scene)
    label = next(c for c,i in sequence_choices(raw) if i==identity)
    steps = tuple(build_staging_step(*spec) for spec in SPECS)
    assert scene.steps[1:8] == steps
    # Keep the story trigger, guard, voice recordings and all non-staging steps.
    starter = replace(original, interaction_sequences=tuple(replace(s, steps=s.steps[:1]+s.steps[8:]) if s is scene else s for s in original.interaction_sequences))
    baseline = canonical_json(starter)
    start = output/"fenna-ohne-schlussregie.studio.json"
    start.write_text(canonical_studio_project(story, baseline))
    target = output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,start),(430,target)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,'Native Interaktionsabläufe')
            select(page,'native-condition-sequence',label)
            saved_steps=page.locator('#native-action-steps textarea')
            if width==1440:
                panel=page.locator('#studio-scene-block')
                panel.locator('button').first.press('Enter')
                panel.locator('#scene-block-load').click()
                expect(panel.locator('#scene-block-loaded textarea, #scene-block-loaded input').first).to_have_value(label)
                select(page,'scene-block-position','2. '+sequence_steps(baseline,identity)[1])
                listing=panel.locator('#scene-block-list textarea')
                for i,(kind,actor,animation,sound,direction,duration) in enumerate(SPECS):
                    select(page,'scene-block-kind',kind)
                    if actor: select(page,'scene-block-actor',actor)
                    if animation: select(page,'scene-block-animation',animation)
                    if sound: select(page,'scene-block-sound',sound)
                    if direction: select(page,'scene-block-direction',{'W':'West'}[direction])
                    if duration is not None:
                        field=panel.locator('#scene-block-duration input')
                        field.fill(str(duration))
                        field.press('Tab')
                    panel.locator('#scene-block-add').click()
                    expect(listing).to_have_value(describe_block(steps[:i+1]))
                panel.locator('#scene-block-review').click()
                expect(panel.locator('#scene-block-status textarea, #scene-block-status input').first).to_have_value('7 Regieschritte geprüft. Noch nicht eingefügt.')
                preview=panel.locator('#scene-block-preview')
                expect(preview).to_contain_text('Ton und Musik')
                expect(preview).to_contain_text('Dialog')
                expect(preview).to_contain_text('Release')
                preview.screenshot(path=str(output/'autoren-fenna-regieentwurf.png'))
                panel.locator('#scene-block-adopt').click()
                expect(saved_steps).to_have_value(re.compile(r'Listen[\s\S]*21[\s\S]*Release[\s\S]*26'))
                download(page,'studio-project-save','studio-project-download',target)
            else:
                expect(saved_steps).to_have_value(re.compile(r'Listen[\s\S]*21[\s\S]*Release[\s\S]*26'))
                page.locator('#studio-cutscene-preview').screenshot(path=str(output/'autoren-fenna-regie-mobil.png'))
            download(page,'native-game-export-button','native-game-export-file',output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            page.context.close()
        browser.close()
    saved_story,saved_raw=parse_studio_project(target.read_text())
    assert saved_story==story and parse_document(saved_raw)==original
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()

if __name__=='__main__':
    author(*map(Path,sys.argv[1:]))

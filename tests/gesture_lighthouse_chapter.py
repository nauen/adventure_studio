"""Recreate Fenna's actual native key gesture in the ordinary Studio editor."""
from dataclasses import replace
from pathlib import Path
import os
import sys

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_actors import render_costume_frame
from adventure_studio.studio_named_gesture import gesture_lines
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from examples.lighthouse_chapter.acting import fenna
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab


def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    costume = next(c for c in original.costumes if c.name == 'Fenna')
    clip = next(a for a in costume.animations if a.name == 'KeyTalk')
    east = next(d for d in clip.directions if d.direction == 'E')
    frames = [f for f in costume.frames if f.id.startswith('Ekey')]
    cues = [c for c in original.dialogue_animation_cues if c.animation == 'KeyTalk']
    assert len(frames) == 6 and len(east.commands) == 10 and len(cues) == 3
    # Prepare a repeatable author practice input: remove only the authored
    # gesture's east-facing frames/direction and its three line bindings.
    starter_costume = replace(costume, frames=tuple(f for f in costume.frames if f not in frames),
        animations=tuple(replace(a,directions=tuple(d for d in a.directions if d.direction!='E'))
                         if a.name=='KeyTalk' else a for a in costume.animations))
    starter = replace(original,costumes=tuple(starter_costume if c.name=='Fenna' else c for c in original.costumes),
        dialogue_animation_cues=tuple(c for c in original.dialogue_animation_cues if c not in cues))
    baseline = canonical_json(starter)
    start = output / 'fenna-ohne-schluesselgeste.studio.json'
    start.write_text(canonical_studio_project(story, baseline))
    paths = []
    for frame in frames:
        p = output / (frame.id + '.png')
        fenna('key',int(frame.id[4]),frame.id.endswith('M')).transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(p)
        paths.append(str(p))
    ids = [frame.id for frame in frames]
    order = ','.join(str(ids.index(frame)+1) for frame in east.commands)
    labels = dict((identity,label) for label, identity in gesture_lines(baseline,'Fenna'))
    chosen = [labels[c.line_id] for c in cues]
    assert len(set(chosen)) == 3
    target = output / 'das-geheimnis-des-leuchtturms.studio.json'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width, project in ((1440,start),(430,target)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            expect(page.locator('#story-change-report textarea')).to_have_value('Gemeinsames Studio-Projekt geladen')
            select_studio_tab(page,'Native Interaktionsabläufe')
            select(page,'native-costume-select','Fenna')
            if width==1440:
                panel=page.locator('#native-named-gesture')
                panel.locator('button').first.press('Enter')
                panel.locator('#native-gesture-files input[type=file]').set_input_files(paths)
                panel.locator('#native-gesture-name input, #native-gesture-name textarea').first.fill('KeyTalk')
                select(page,'native-gesture-direction','Ost')
                panel.locator('#native-gesture-order input, #native-gesture-order textarea').first.fill(order)
                # Select all three visibly distinguishable conversation branches.
                picker=panel.locator('#native-gesture-lines')
                for label in chosen:
                    field=picker.get_by_role('combobox')
                    field.click()
                    picker.get_by_role('option',name=label,exact=True).click()
                panel.locator('#native-gesture-review').click()
                status=panel.locator('#native-gesture-status textarea, #native-gesture-status input').first
                expect(status).to_have_value('6 Bilder, 10 Schritte, 3 Dialogzeilen. Noch nicht übernommen.')
                expect(panel.locator('#native-gesture-preview img').first).to_be_visible()
                panel.screenshot(path=str(output/'autoren-fenna-geste.png'))
                panel.locator('#native-gesture-adopt').click()
                expect(status).to_have_value('Geste und Dialogzuordnung gespeichert.')
                download(page,'studio-project-save','studio-project-download',target)
            else:
                select(page,'native-timeline-animation','KeyTalk')
                page.locator('#native-animation-direction input').click()
                page.locator('#native-animation-direction').get_by_role('option',name='E',exact=True).click()
                expect(page.locator('#native-animation-direction input')).to_have_value('E')
                page.locator('#native-timeline-gallery').screenshot(path=str(output/'autoren-fenna-mobil.png'))
            download(page,'native-game-export-button','native-game-export-file',
                output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            page.context.close()
        browser.close()
    restored_story, restored_raw = parse_studio_project(target.read_text())
    final = parse_document(restored_raw)
    assert restored_story == story and final.dialogue_animation_cues == original.dialogue_animation_cues
    saved = next(c for c in final.costumes if c.name=='Fenna')
    assert next(a for a in saved.animations if a.name=='KeyTalk') == clip
    for frame in frames:
        fitted=next(f for f in saved.frames if f.id==frame.id)
        assert (fitted.width,fitted.height,fitted.offset_x,fitted.offset_y,fitted.advance_x,fitted.advance_y)==(frame.width,frame.height,frame.offset_x,frame.offset_y,frame.advance_x,frame.advance_y)
        assert render_costume_frame(raw,'Fenna',frame.id).tobytes()==render_costume_frame(restored_raw,'Fenna',frame.id).tobytes()
    assert replace(final,costumes=original.costumes)==original
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()


if __name__=='__main__':
    author(*map(Path,sys.argv[1:]))


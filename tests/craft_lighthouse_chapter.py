"""Re-author the linked workshop crafting puzzle from a valid practice project."""
from dataclasses import replace
from pathlib import Path
import os
import re
import sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import author_use_consumption, compose_story_project
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

def author(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story_raw, native_raw = parse_studio_project(source.read_text())
    story = parse_story_document(story_raw)
    original = parse_document(native_raw)
    recipe = next(r for r in story.recipes if r.id == "RepairFuse")
    # Keep the original painted inventory objects and puzzle target. The
    # practice story has no recipe, uses wire as a temporary power-box key,
    # and has an already painted, prepared pickup intended as the result.
    starter = replace(story, recipes=tuple(r for r in story.recipes if r != recipe),
        puzzles=tuple(replace(p, requires=("Wire",)) if p.id == "RestorePower" else p for p in story.puzzles),
        items=tuple(replace(i, role="pickup", keep_unreferenced=True) if i.id=="RepairedFuse"
                    else replace(i, keep_unreferenced=True) if i.id=="BrokenFuse" else i for i in story.items))
    start_story=canonical_story_json(starter)
    start_native=compose_story_project(start_story, author_use_consumption(native_raw,"Workshop","DoorLocalRestorePower",False,item_id="RepairedFuse"))
    start=output/"werkstatt-ohne-reparaturkette.studio.json"
    start.write_text(canonical_studio_project(start_story,start_native))
    target=output/"das-geheimnis-des-leuchtturms.studio.json"
    labels={i.id:f"{i.name} ({next(s.title for s in story.scenes if s.id==i.scene_id)})" for i in story.items}
    puzzle=next(p for p in story.puzzles if p.id=="RestorePower")
    puzzle_label=f"{puzzle.title} ({next(s.title for s in story.scenes if s.id==puzzle.scene_id)})"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,start),(430,target)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            story_report=page.locator('#story-change-report textarea')
            expect(story_report).to_have_value('Gemeinsames Studio-Projekt geladen')
            if width==1440:
                select_studio_tab(page,'Rätsel')
                panel=page.locator('#story-crafting-chain')
                panel.locator('button').first.press('Enter')
                def pick_chain(field, label):
                    control = panel.locator(f"#{field}")
                    box = control.locator("input")
                    if box.input_value() != label:
                        box.click()
                        control.get_by_role("option", name=label, exact=True).click()
                        expect(box).to_have_value(label)
                pick_chain('story-chain-first',labels['Wire'])
                pick_chain('story-chain-second',labels['BrokenFuse'])
                pick_chain('story-chain-result',labels['RepairedFuse'])
                pick_chain('story-chain-puzzle',puzzle_label)
                panel.locator('#story-chain-text textarea, #story-chain-text input').first.fill(recipe.title)
                panel.locator('#story-chain-preview').click()
                expect(story_report).to_have_value(re.compile(r'VORSCHAU[\s\S]*item RepairedFuse[\s\S]*puzzle RestorePower[\s\S]*recipe Recipe1'))
                panel.screenshot(path=str(output/'autoren-werkstatt-raetselkette.png'))
                page.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
                expect(story_report).to_have_value(re.compile(r'ÜBERNOMMEN:[\s\S]*recipe Recipe1'))
                select_studio_tab(page,'Native Interaktionsabläufe')
                page.locator('#native-sync').click()
                expect(page.locator('#native-project-report textarea, #native-project-report input').first).to_have_value(re.compile('Story-Räume übernommen'))
                select(page,'native-room','Workshop')
                expect(page.locator('#native-workspace-context textarea, #native-workspace-context input').first).to_have_value('Workshop')
                select(page,'native-hotspot','DoorLocalRestorePower')
                handovers=page.locator('#native-use-consumptions textarea')
                expect(handovers).to_have_value(re.compile(r'Workshop: RepairedFuse → DoorLocalRestorePower \(behalten\)'))
                # The declared Use rule supplies its source automatically.
                source_label = next(h.label for r in original.rooms if r.name=='Workshop' for h in r.hotspots if h.id=='RepairedFuse')
                expect(page.locator('#native-use-source input')).to_have_value('Workshop: '+source_label)
                page.locator('#native-use-consume').click()
                expect(handovers).to_have_value(re.compile(r'Workshop: RepairedFuse → DoorLocalRestorePower \(verbrauchen\)'))
                download(page,'studio-project-save','studio-project-download',target)
            else:
                select_studio_tab(page,'Native Interaktionsabläufe')
                expect(page.locator('#native-use-consumptions textarea')).to_have_value(re.compile(r'Workshop: RepairedFuse → DoorLocalRestorePower \(verbrauchen\)'))
            download(page,'native-game-export-button','native-game-export-file',output/('das-geheimnis-des-leuchtturms.zip' if width==1440 else 'mobil.zip'))
            page.context.close()
        browser.close()
    saved_story,saved_native=parse_studio_project(target.read_text())
    changed=parse_story_document(saved_story)
    expected=replace(story, recipes=tuple(replace(r,id='Recipe1') if r==recipe else r for r in story.recipes),
                     items=tuple(replace(i,keep_unreferenced=True) if i.id=='BrokenFuse' else i for i in story.items))
    assert changed==expected
    assert parse_document(saved_native)==original
    assert (output/'das-geheimnis-des-leuchtturms.zip').read_bytes()==(output/'mobil.zip').read_bytes()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))

"""Re-author the actual Fenna conversation: clues first, reward on chosen reply."""
from pathlib import Path
import os
import re
import sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import (dialogue_voice_lines, dialogue_animation_lines,
    edit_dialogue_voice, edit_dialogue_animation, compose_story_project)
from adventure_studio.studio_service import change_dialogue_next, change_item_giver
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

OBSOLETE=("room.harbor.dialogue.0.choice.0.reply.3","room.harbor.dialogue.0.choice.1.reply.2")
WORK="HarborMaster: Der Sicherungskasten spuckt Funken."
RETURN="FennaChart: Die Karte haengt am Kai."

def author(source,output):
    output.mkdir(parents=True,exist_ok=True)
    story,raw=parse_studio_project(source.read_text())
    original=parse_document(raw)
    voices={key:label for label,key in dialogue_voice_lines(raw)}
    gestures={key:label for label,key in dialogue_animation_lines(raw)}
    item=next(i for i in parse_story_document(story).items if i.id=="WorkshopKey")
    choice=next(c for c in parse_story_document(story).dialogue_choices if c.id=="AskKey")
    item_label=f"{item.name} ({item.scene_id})"
    choice_label=f"{choice.id}: {choice.text}"
    # Reference outcome: removing only duplicate no-longer-spoken occurrences
    # leaves the original voice media and all other native content intact.
    expected_raw=raw
    for identity in OBSOLETE:
        expected_raw=edit_dialogue_voice(expected_raw,identity,"de",None,remove=True)
        expected_raw=edit_dialogue_animation(expected_raw,identity,None)
    expected_story=change_dialogue_next(story,"Work","FennaChart").story_json
    expected_story=change_item_giver(expected_story,"WorkshopKey","HarborMaster","AskKey").story_json
    expected=parse_document(compose_story_project(expected_story,expected_raw))
    saved=output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,saved)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            report=page.locator('#story-change-report textarea')
            expect(report).to_have_value('Gemeinsames Studio-Projekt geladen')
            if width==1440:
                select_studio_tab(page,"Native Interaktionsabläufe")
                native_report=page.locator('#native-project-report :is(input,textarea)').first
                for identity in OBSOLETE:
                    # Each old reply occurrence had its own native media binding.
                    # Remove that binding, not its audio resource or costume.
                    select(page,"native-dialogue-voice-line",voices[identity])
                    page.locator('#native-dialogue-voice-language textarea').fill("de")
                    page.get_by_role("button",name="Dialogaufnahme entfernen",exact=True).click()
                    expect(native_report).to_have_value("Interaktionsablauf geändert und validiert")
                    expect(page.locator('#native-dialogue-voice-line input')).to_have_value("")
                    select(page,"native-dialogue-line",gestures[identity])
                    expect(page.locator('#native-dialogue-animation input')).to_have_value("KeyTalk")
                    page.get_by_role("button",name="Sprechanimation entfernen",exact=True).click()
                    expect(page.locator('#native-dialogue-animation input')).to_have_value("")
                select_studio_tab(page,"Dialogzeilen")
                select(page,"story-dialogue-line-select",WORK)
                expect(page.locator('#story-dialogue-next-line input')).to_have_value(re.compile("^Key:"))
                select(page,"story-dialogue-next-line",RETURN)
                page.locator('#story-dialogue-next-save').click()
                expect(report).to_have_value(re.compile("^VORSCHAU"))
                page.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
                expect(report).to_have_value(re.compile("^ÜBERNOMMEN"))
            else:
                select_studio_tab(page,"Dialogzeilen")
                select(page,"story-dialogue-line-select",WORK)
                expect(page.locator('#story-dialogue-next-line input')).to_have_value(RETURN)
            select_studio_tab(page,"Gegenstände")
            select(page,"story-item-select",item_label)
            expect(page.locator('#story-item-giver input')).to_have_value("Fenna")
            if width==1440:
                select(page,"story-item-reward-choice",choice_label)
                page.locator('#story-item-giver-save').click()
                expect(report).to_have_value(re.compile("^VORSCHAU"))
                page.get_by_role('button',name='Geprüfte Änderung jetzt übernehmen',exact=True).click()
                expect(report).to_have_value(re.compile("^ÜBERNOMMEN"))
                select(page,"story-item-select",item_label)
            expect(page.locator('#story-item-reward-choice input')).to_have_value(choice_label)
            page.locator('#story-item-reward-choice').screenshot(path=str(output/f"autoren-schluesselentscheidung-{width}.png"))
            select_studio_tab(page,"Native Interaktionsabläufe")
            if width==1440:
                page.locator('#native-sync').click()
                expect(page.locator('#native-project-report :is(input,textarea)').first).to_have_value(re.compile("Story-Räume übernommen"))
                download(page,"studio-project-save","studio-project-download",saved)
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    s,n=parse_studio_project(saved.read_text())
    final=parse_document(n)
    assert s==expected_story and final==expected
    assert final.costumes==original.costumes and final.actors==original.actors and final.sound_assets==original.sound_assets
    assert final.room_cues==original.room_cues and final.interaction_sequences==original.interaction_sequences
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

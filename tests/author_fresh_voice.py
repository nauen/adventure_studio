"""Finish the genuine fresh Studio project with readable German captions and role audio."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document,canonical_json
from adventure_studio.studio_sequences import author_story_subtitles,compose_story_project
from adventure_studio.scumm_verb_presentation import GERMAN_CLASSIC_ACTION_NAMES
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
ORDER=("Give","PickUp","Use","Open","LookAt","Push","Close","TalkTo","Pull","WalkTo")

def author(source,output,expected_hash):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==expected_hash
    story,raw=parse_studio_project(source.read_text())
    target=output/"die-letzte-nachtwache.studio.json";game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
    assert parse_document(raw).ego_costume=="MaraOriginal"
    assert len(voice_targets(raw))==1 and not voice_targets(raw)[0].sound_id
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        def click(id_):p.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        try:
            open_project(source);select_studio_tab(p,"Projektübersicht")
            panel=p.locator("#studio-classic-actions");panel.locator("button").first.press("Enter")
            panel.get_by_role("button",name="Gespeicherte Beschriftungen laden").click()
            expect(field("studio-classic-status")).to_have_value("Gespeicherte Beschriftungen geladen.")
            panel.get_by_role("button",name="Deutsche Kurzbeschriftungen").click()
            expect(field("studio-classic-status")).to_have_value("Vorlage geladen. Noch nicht gespeichert.")
            panel.get_by_role("button",name="Startbeschriftungen übernehmen").click()
            expect(field("studio-classic-status")).to_have_value("Startbeschriftungen gespeichert.")
            raw=canonical_json(replace(parse_document(raw),classic_action_labels=tuple((verb,GERMAN_CLASSIC_ACTION_NAMES[verb]) for verb in ORDER)))
            select_studio_tab(p,"Native Interaktionsabläufe")
            sub=p.locator("#room-story-subtitles");sub.locator("button").first.press("Enter")
            for room in ("StartKai","GoalKajute"):
                select(p,"native-room",room);expect(field("native-workspace-context")).to_have_value(room)
                select(p,"room-story-subtitle-align","Zentriert")
                for id_,v in (("x",160),("y",18),("right",304)):fill("room-story-subtitle-"+id_,v)
                click("room-story-subtitle-save");expect(field("native-project-report")).to_have_value("Story-Untertitel gespeichert.")
                raw=author_story_subtitles(raw,room,SpeechPlacement(160,18,"center",304))
            before=output/"nachtwache-presentation-authoring.studio.json"
            download(p,"studio-project-save","studio-project-download",before)
            ss,unvoiced=parse_studio_project(before.read_text());assert ss==story and parse_document(unvoiced)==parse_document(compose_story_project(ss,raw))
            print("Actual fresh authored presentation stored.",flush=True)
            open_project(before);select_studio_tab(p,"Native Interaktionsabläufe")
            panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            [(label,role)]=role_choices(unvoiced);[entry]=role_plan(unvoiced,role)
            select(p,"studio-voice-role",label);select(p,"studio-voice-model","de_DE-kerstin-low.onnx")
            click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("1 Zeilen geladen.")
            _,room,subtitle,_=entry
            select(p,"studio-voice-line",f"1. {room}: {subtitle}")
            expect(field("studio-voice-spoken")).to_have_value(subtitle)
            fill("studio-voice-spoken",subtitle.replace("Schluessel","Schlüssel"))
            click("studio-voice-correct");expect(p.locator("#studio-voice-plan-status")).to_contain_text("Aussprachekorrektur gespeichert.")
            click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("1 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
            waveform=p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen");expect(waveform).to_be_visible()
            panel.screenshot(path=str(output/"nachtwache-fenna-stimme.png"))
            click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("1 Sprachzeilen gespeichert.")
            checkpoint=output/"nachtwache-voice-authoring.studio.json"
            download(p,"studio-project-save","studio-project-download",checkpoint)
            ss,rr=parse_studio_project(checkpoint.read_text());assert ss==story
            final=parse_document(rr);prior=parse_document(unvoiced)
            assert replace(final,sound_assets=prior.sound_assets,dialogue_voice_cues=prior.dialogue_voice_cues)==prior
            assert len(voice_targets(rr))==1 and voice_targets(rr)[0].sound_id
            target.write_bytes(checkpoint.read_bytes())
            print("Actual fresh project voiced and saved.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(target,430);select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==final
            print("Fresh Studio desktop/mobile exports byte-identical.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

"""Normal Studio WAV review and deliberate replacement of the actual existing room score."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,re,sys

from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_original_audio import review_original_audio,adopt_original_audio
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

BASE="9bd6580b023ca6b68cb58e226c1bdd4c8d44e2f32210aa0de9c4560363b2eea4"
ROOM="MeridianChamber"
ID="MeridianChamberScore"


def author(source,original,out):
    assert sha256(source.read_bytes()).hexdigest()==BASE
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    wav=original.read_bytes()
    plan=review_original_audio(raw,ROOM,ID,wav,True)
    expected=adopt_original_audio(raw,ROOM,ID,wav,True,plan)
    wanted=parse_document(expected)
    old_sound=next(a for a in old.sound_assets if a.id==ID)
    new_sound=next(a for a in wanted.sound_assets if a.id==ID)
    assert old_sound.voc!=new_sound.voc and new_sound.voc==plan.voc
    assert replace(wanted,sound_assets=old.sound_assets)==old
    out.mkdir(parents=True,exist_ok=True)
    (out/"native-preview.wav").write_bytes(plan.audio)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);page=None
        def field(id_):return page.locator(f"#{id_} :is(input,textarea)").first
        def open_project(path,width):
            nonlocal page
            if page is not None:page.context.close()
            page=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(page,"Native Interaktionsabläufe")
        try:
            open_project(source,1440)
            select(page,"native-room",ROOM)
            expect(field("native-workspace-context")).to_have_value(ROOM)
            accordion=page.locator("#original-audio")
            if not page.locator("#original-audio-load").is_visible():accordion.locator("button").first.press("Enter")
            page.locator("#original-audio-load").click()
            expect(field("original-audio-context")).to_have_value(ROOM)
            select(page,"original-audio-id",ID)
            page.locator("#original-audio-file input[type=file]").set_input_files(str(original))
            page.locator("#original-audio-replace input[type=checkbox]").check()
            page.locator("#original-audio-review").click()
            expect(field("original-audio-summary")).to_have_value(plan.description)
            expect(page.get_by_test_id("waveform-Tatsächliche native Tonfassung").locator("button.play-pause-button")).to_be_enabled()
            accordion.screenshot(path=str(out/"studio-wav-preview.png"))
            download(page,"studio-project-save","studio-project-download",out/"not-applied.studio.json")
            assert (out/"not-applied.studio.json").read_bytes()==source.read_bytes()
            page.locator("#original-audio-adopt").click()
            expect(field("original-audio-summary")).to_have_value("Originalton gespeichert.")
            final=out/"das-letzte-sternzeichen.studio.json"
            download(page,"studio-project-save","studio-project-download",final)
            assert final.read_text()==canonical_studio_project(story,expected)
            ss,n=parse_studio_project(final.read_text());assert ss==story and parse_document(n)==wanted
            game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
            download(page,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(page,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as zip_:assert parse_document(zip_.read("project.json").decode())==wanted
            result={"passed":True,"source_project_sha256":BASE,"original_wav_sha256":sha256(wav).hexdigest(),
                    "native_voc_sha256":sha256(plan.voc).hexdigest(),"project_sha256":sha256(final.read_bytes()).hexdigest(),
                    "game_sha256":sha256(game.read_bytes()).hexdigest(),"desktop_mobile_zip_equal":True,
                    "all_other_project_data_preserved":True}
            (out/"original-audio-evidence.json").write_text(json.dumps(result,indent=2)+"\n")
            print(json.dumps(result),flush=True)
        except BaseException:
            if page is not None:page.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()


if __name__=="__main__":author(*map(Path,sys.argv[1:]))

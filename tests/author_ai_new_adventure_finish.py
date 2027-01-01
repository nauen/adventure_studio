"""Finish the actual green Studio authoring checkpoint without rebuilding its media."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_costume_room_palette import pack_local_costumes
from adventure_studio.studio_costume_palette_fit import prepare_costume_palette_fit
from adventure_studio.studio_role_voices import role_choices,role_plan,voice_targets
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="7a66a2b61925a3f90d5090519659e3117919fd0d46c5472f0c062c237e05ad15"

def finish(source,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    assert old.actors[0].costume=="FennaOriginal" and old.actors[0].talk_hotspot=="Fenna"
    assert old.actors[0].x==208 and old.actors[0].y==132
    try:pack_local_costumes(old)
    except ValueError as exc:assert "no free COST color slots in Werkraum" in str(exc)
    else:raise AssertionError("Expected actual saturated native palette")
    fit=prepare_costume_palette_fit(raw,"FennaOriginal")
    assert len(fit.changes)==1
    print("Actual fitted costume:",fit.summary,flush=True)
    out.mkdir(parents=True,exist_ok=True)
    fitted=out/"sternzeichen-fitted-costume.studio.json"
    final=out/"das-letzte-sternzeichen.studio.json"
    game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def click(id_):p.locator("#"+id_).click()
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(source)
            select(p,"native-costume-select","FennaOriginal")
            panel=p.locator("#costume-palette-fit");panel.locator("button").first.press("Enter")
            click("costume-palette-fit-review")
            expect(field("costume-palette-fit-status")).to_have_value(fit.summary)
            panel.screenshot(path=str(out/"fenna-palettenpruefung.png"))
            untouched=out/"sternzeichen-preview-only.studio.json"
            download(p,"studio-project-save","studio-project-download",untouched)
            assert untouched.read_bytes()==source.read_bytes()
            click("costume-palette-fit-adopt")
            expect(field("costume-palette-fit-status")).to_have_value("Geprüfte Kostümfarben übernommen.")
            download(p,"studio-project-save","studio-project-download",fitted)
            ss,rr=parse_studio_project(fitted.read_text());new=parse_document(rr)
            assert ss==story and new==parse_document(fit.project)
            assert new.rooms==old.rooms and new.actors==old.actors and new.sound_assets==old.sound_assets
            before=next(c for c in old.costumes if c.name=="FennaOriginal")
            after=next(c for c in new.costumes if c.name=="FennaOriginal")
            assert replace(after,palette=before.palette)==before
            pack_local_costumes(new)
            print("Actual costume fit saved, every other resource unchanged, exact native palette allocation succeeds.",flush=True)
            open_project(fitted)
            select(p,"native-costume-select","FennaOriginal")
            panel=p.locator("#costume-palette-fit");panel.locator("button").first.press("Enter")
            click("costume-palette-fit-review")
            expect(field("costume-palette-fit-status")).to_have_value(re.compile("Kostüm passt bereits exakt."))
            expect(p.locator("#costume-palette-fit-adopt")).to_be_disabled()
            panel=p.locator("#studio-role-voice");panel.locator("button").first.press("Enter")
            [(label,role)]=role_choices(rr);[entry]=role_plan(rr,role)
            select(p,"studio-voice-role",label);select(p,"studio-voice-model","de_DE-kerstin-low.onnx")
            click("studio-voice-load");expect(p.locator("#studio-voice-plan-status")).to_contain_text("1 Zeilen geladen.")
            _,scene,subtitle,_=entry
            assert "bevor die Wolken kommen" in subtitle
            select(p,"studio-voice-line",f"1. {scene}: {subtitle}")
            click("studio-voice-prepare");expect(p.locator("#studio-voice-status")).to_contain_text("1 Zeilen vorbereitet. Noch nicht zugeordnet.",timeout=240000)
            expect(p.get_by_test_id("waveform-Alle vorbereiteten Aufnahmen")).to_be_visible()
            panel.screenshot(path=str(out/"fenna-stimme.png"))
            click("studio-voice-adopt");expect(p.locator("#studio-voice-status")).to_contain_text("1 Sprachzeilen gespeichert.")
            download(p,"studio-project-save","studio-project-download",final)
            ss,rr=parse_studio_project(final.read_text());voiced=parse_document(rr)
            assert ss==story and replace(voiced,sound_assets=new.sound_assets,dialogue_voice_cues=new.dialogue_voice_cues)==new
            assert len(voice_targets(rr))==1 and voice_targets(rr)[0].sound_id
            print("Original voiced Studio project saved:",sha256(final.read_bytes()).hexdigest(),flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==voiced
            print("Desktop/mobile native exports byte-identical:",sha256(game.read_bytes()).hexdigest(),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":finish(*map(Path,sys.argv[1:]))

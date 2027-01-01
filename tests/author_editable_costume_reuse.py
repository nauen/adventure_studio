"""Actual source Lighthouse Fenna -> ordinary Studio copy -> voiced Sternzeichen."""
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_editable_costume import editable_costume_choices,prepare_editable_costume_copy
from adventure_studio.studio_costume_palette_fit import prepare_costume_palette_fit
from adventure_studio.studio_actors import actor_summary
from adventure_studio.studio_sequences import dialogue_animation_lines,edit_dialogue_animation
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="79ec99b0b78a1fcf6b0cdf841d3aed53b34fc37a99b2ad2ecf9a88e9ac279fef"
TARGET_SHA="13c08da985410061e93f147713bc79453f3132e8eccdcfeebca452a4046e4211"
NAME="FennaLeuchtturm"
ACTOR="SpeakerFenna"
def author(src,target,out):
    assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
    assert sha256(target.read_bytes()).hexdigest()==TARGET_SHA
    source=src.read_text();story,raw=parse_studio_project(target.read_text())
    _,source_native=parse_studio_project(source);srcdoc=parse_document(source_native);original=next(c for c in srcdoc.costumes if c.name=="Fenna")
    assert len(original.frames)==34 and "KeyTalk" in {a.name for a in original.animations}
    old=parse_document(raw);assert old.actors[0].costume=="FennaOriginal"
    options=editable_costume_choices(source)
    proposal=prepare_editable_costume_copy(raw,source,"Fenna",NAME,ACTOR)
    expected=parse_document(proposal.project)
    out.mkdir(parents=True,exist_ok=True)
    copy=out/"sternzeichen-exakte-kostuemkopie.studio.json"
    final=out/"das-letzte-sternzeichen.studio.json";game=out/"das-letzte-sternzeichen.zip";mobile=out/"mobil.zip"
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
            select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(target)
            panel=p.locator("#editable-costume-copy");panel.locator("button").first.press("Enter")
            p.locator("#editable-costume-source input[type=file]").set_input_files(str(src))
            expect(p.locator("#editable-costume-source")).to_contain_text(src.name)
            click("editable-costume-load")
            expect(field("editable-costume-loaded")).to_have_value(f"{len(options)} editierbare Costumes geladen.")
            select(p,"editable-costume-source-name",next(label for label,value in options if value=="Fenna"))
            fill("editable-costume-target-name",NAME);select(p,"editable-costume-actor",ACTOR)
            click("editable-costume-preview")
            expect(field("editable-costume-status")).to_have_value("NOCH NICHT ÜBERNOMMEN\n"+proposal.summary)
            panel.screenshot(path=str(out/"studio-kostuemvorschau.png"))
            unchanged=out/"sternzeichen-vorschau-unveraendert.studio.json"
            download(p,"studio-project-save","studio-project-download",unchanged)
            assert unchanged.read_bytes()==target.read_bytes()
            click("editable-costume-adopt")
            expect(field("editable-costume-status")).to_have_value(f"Editierbare Costume {NAME} übernommen.")
            expect(p.get_by_role("textbox",name="Actors im Projekt",exact=True)).to_have_value(actor_summary(proposal.project))
            download(p,"studio-project-save","studio-project-download",copy)
            ss,rr=parse_studio_project(copy.read_text());new=parse_document(rr)
            assert ss==story and new==expected
            assert new.costumes[-1]==replace(original,name=NAME)
            assert new.actors[0]==replace(old.actors[0],costume=NAME)
            assert replace(new,costumes=old.costumes,actors=old.actors)==old
            assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
            print("Exact independent editable costume copy, all 34 original frames and named animations, assigned actor saved.",flush=True)
            open_project(copy);select(p,"native-costume-select",NAME)
            fit=prepare_costume_palette_fit(rr,NAME)
            assert len(fit.changes)==1
            panel=p.locator("#costume-palette-fit");panel.locator("button").first.press("Enter")
            click("costume-palette-fit-review");expect(field("costume-palette-fit-status")).to_have_value(fit.summary)
            panel.screenshot(path=str(out/"studio-kostuempalette.png"))
            click("costume-palette-fit-adopt");expect(field("costume-palette-fit-status")).to_have_value("Geprüfte Kostümfarben übernommen.")
            fitted=out/"sternzeichen-fitted-costume.studio.json"
            download(p,"studio-project-save","studio-project-download",fitted)
            ss,rr=parse_studio_project(fitted.read_text());fitted_doc=parse_document(rr)
            assert ss==story and fitted_doc==parse_document(fit.project)
            assert replace(fitted_doc.costumes[-1],palette=original.palette,name=original.name)==original
            assert fitted_doc.rooms==old.rooms and fitted_doc.sound_assets==old.sound_assets and fitted_doc.dialogue_voice_cues==old.dialogue_voice_cues
            # Prove direct use of a preserved named animation in the existing
            # dialogue editor, not merely a still imported costume image.
            open_project(fitted)
            [(label,line)]=dialogue_animation_lines(rr)
            assert "SpeakerFenna" in label
            select(p,"native-dialogue-line",label)
            select(p,"native-dialogue-animation","KeyTalk")
            p.get_by_role("button",name="Sprechanimation zuweisen",exact=True).click()
            want=edit_dialogue_animation(rr,line,"KeyTalk",True)
            expect(field("native-project-report")).to_have_value(re.compile("Interaktionsablauf geändert und validiert|Sprechanimation.*gespeichert"))
            download(p,"studio-project-save","studio-project-download",final)
            ss,rr=parse_studio_project(final.read_text());gesture=parse_document(rr)
            assert ss==story and gesture==parse_document(want)
            assert gesture.dialogue_animation_cues[0].animation=="KeyTalk"
            assert gesture.dialogue_voice_cues==old.dialogue_voice_cues
            print("Original named KeyTalk assigned to existing Fenna speech; saved, exact other project resources.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==gesture
            print("Desktop/mobile native export byte-identical.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

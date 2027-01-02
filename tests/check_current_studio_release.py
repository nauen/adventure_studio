"""Installable Studio qualification on the actual accepted original adventures."""
from hashlib import sha256
from dataclasses import replace
import json
import platform
import re
from shutil import copyfile
from pathlib import Path
import sys
from zipfile import ZipFile
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story import Placement
from adventure_studio.story_document import parse_story_document, canonical_story_json
from adventure_studio.studio_sequences import compose_story_project
from studio_browser_tabs import select_studio_tab


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def download(page, button, widget, path):
    anchor=page.locator(f"#{widget} a[download]").first
    old=anchor.get_attribute("href") if anchor.count() else None
    page.locator(f"#{button}").click()
    page.wait_for_function(
        "([selector,old]) => { const link=document.querySelector(selector); "
        "return link && link.getAttribute('href') !== old; }",
        arg=[f"#{widget} a[download]",old],timeout=240000)
    with page.expect_download() as downloaded:
        anchor.click()
    downloaded.value.save_as(str(path))


def native_files(archive):
    with ZipFile(archive) as z:
        assert z.testzip() is None
        names=[n for n in z.namelist() if n.endswith((".000",".001",".sou",".scummvm"))]
        assert "tentacle.000" in names and "tentacle.001" in names
        return {n:sha256(z.read(n)).hexdigest() for n in names}


def qualify(project,baseline,output,expected_source,expected_game,checkpoint=None):
    assert digest(project)==expected_source
    assert digest(baseline)==expected_game
    output.mkdir(parents=True,exist_ok=True)
    name=project.name.removesuffix(".studio.json")
    saved=output/project.name;mobile_saved=output/"mobile.studio.json"
    desktop=output/f"{name}.zip";mobile=output/"mobile.zip"
    story,raw=parse_studio_project(project.read_text())
    model=parse_document(raw)
    if name=="das-geheimnis-des-leuchtturms":
        # Actual accepted wide painted project: an ordinary save preserves the
        # native artwork position. A reviewed whole footprint owns its click
        # rectangle; only legacy art without that claim follows Story placement.
        old=next(h for r in model.rooms if r.name=="Harbor" for h in r.hotspots if h.id=="WorkshopKey")
        assert old.x==200 and old.authored_sprite
        ss=parse_story_document(story)
        assert not any(p.item_id=="WorkshopKey" for p in ss.placements)
        current=parse_document(compose_story_project(story,raw))
        assert next(h for r in current.rooms if r.name=="Harbor" for h in r.hotspots if h.id=="WorkshopKey").x==old.x
        edit=canonical_story_json(replace(ss,placements=(*ss.placements,Placement("WorkshopKey",208,100))))
        moved=parse_document(compose_story_project(edit,raw))
        position=next(h for r in moved.rooms if r.name=="Harbor" for h in r.hotspots if h.id=="WorkshopKey")
        if old.authored_image_bounds:
            assert (position.x,position.y,position.width,position.height)==(old.x,old.y,old.width,old.height)
            print("Reviewed native artwork footprint and click area retained.",flush=True)
        else:
            assert position.x==208
            print("Legacy original artwork position retained; deliberate Story placement remains editable.",flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({} if platform.system()=="Darwin" else {"channel":"chrome"}),headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000)
        try:
            def open_project(path,width):
                page=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
                page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                page.locator("#studio-project-file input[type=file]").set_input_files(str(path))
                expect(page.locator("#story-change-report :is(input,textarea)").first).to_have_value("Gemeinsames Studio-Projekt geladen")
                select_studio_tab(page,"Native Interaktionsabläufe")
                return page
            page=None
            if checkpoint is None:
                page=open_project(project,1440)
                download(page,"studio-project-save","studio-project-download",saved)
                actual,actual_native=parse_studio_project(saved.read_text())
                assert actual==story and parse_document(actual_native)==model,"Existing project changed on normal save"
                download(page,"native-game-export-button","native-game-export-file",desktop)
                page.screenshot(path=str(output/"desktop-export.png"))
                page.context.close()
                page=open_project(saved,430)
                download(page,"studio-project-save","studio-project-download",mobile_saved)
                assert mobile_saved.read_bytes()==saved.read_bytes(),"Reopened current save not byte-stable"
                download(page,"native-game-export-button","native-game-export-file",mobile)
                page.screenshot(path=str(output/"mobile-export.png"))
                assert mobile.read_bytes()==desktop.read_bytes(),"Desktop/mobile exports differ"
                with ZipFile(desktop) as z:
                    assert parse_document(z.read("project.json").decode())==model
            else:
                # The prior real Mac browser already saved/reopened and exported
                # both viewports. Reuse those exact bytes; only the author edit
                # was blocked by the test's unnecessary fixture import.
                assert platform.system()=="Darwin"
                for dest,expected in ((saved,expected_source),(mobile_saved,expected_source),
                                      (desktop,expected_game),(mobile,expected_game)):
                    previous=checkpoint/dest.name
                    assert digest(previous)==expected,(previous,digest(previous),expected)
                    copyfile(previous,dest)
                for image in ("desktop-export.png","mobile-export.png"):
                    copyfile(checkpoint/image,output/image)
                actual,actual_native=parse_studio_project(saved.read_text())
                assert actual==story and parse_document(actual_native)==model
                with ZipFile(desktop) as z:
                    assert parse_document(z.read("project.json").decode())==model
                print("Verified exact saved Mac baseline from prior browser run; resume only the author edit.",flush=True)
            old_files=native_files(baseline);new_files=native_files(desktop)
            evidence={"project":name,"source_project_sha256":digest(project),"source_game_sha256":digest(baseline),
                      "saved_project_sha256":digest(saved),"new_game_sha256":digest(desktop),
                      "original_project_unchanged":digest(project)==expected_source,
                      "normal_save_equivalent":True,"normal_reopen_byte_identical":True,
                      "desktop_mobile_zip_equal":True,"previous_zip_equal":desktop.read_bytes()==baseline.read_bytes(),
                      "previous_native_files":old_files,"new_native_files":new_files,
                      "previous_native_files_equal":old_files==new_files}
            if platform.system()=="Darwin":
                # A real author edit on the installed Mac Studio, on a separate
                # copy. Keep the release project and game comparison byte-exact.
                from adventure_studio.studio_service import change_puzzle
                if page is not None:page.context.close()
                page=open_project(saved,1440)
                select_studio_tab(page,"Rätsel")
                puzzle=next(x for x in parse_story_document(story).puzzles if x.id=="VermaechtnisGoal")
                box=page.locator("#story-puzzle-select input")
                if box.input_value()!=puzzle.title:
                    box.click(no_wait_after=True)
                    page.get_by_role("option",name=puzzle.title,exact=True).click(no_wait_after=True)
                    expect(box).to_have_value(puzzle.title)
                title=page.get_by_role("textbox",name="Rätseltitel",exact=True)
                expect(title).to_have_value(puzzle.title)
                expect(page.locator("#story-puzzle-target-name :is(input,textarea)").first).to_have_value(puzzle.target_label)
                updated_title="Vaters Sternbuch ist gerettet."
                title.fill(updated_title);title.press("Tab")
                expect(title).to_have_value(updated_title)
                page.get_by_role("button",name="Rätseländerung prüfen",exact=True).click()
                report=page.locator("#story-change-report :is(input,textarea)").first
                expect(report).to_have_value(re.compile(r"VORSCHAU[\s\S]*geändert: puzzle VermaechtnisGoal"))
                page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
                expect(report).to_have_value(re.compile("ÜBERNOMMEN"))
                select_studio_tab(page,"Native Interaktionsabläufe")
                page.locator("#native-sync").click()
                expect(page.locator("#native-project-report :is(input,textarea)").first).to_have_value(re.compile("Story-Räume übernommen"))
                edited=output/"edited-mac.studio.json"
                download(page,"studio-project-save","studio-project-download",edited)
                edited_story,edited_native=parse_studio_project(edited.read_text())
                expected_edit=change_puzzle(story,puzzle.id,updated_title,puzzle.requires,puzzle.target_label,puzzle.target_description).story_json
                assert edited_story==expected_edit
                assert parse_document(edited_native)==parse_document(compose_story_project(expected_edit,raw))
                page.context.close()
                page=open_project(edited,430)
                download(page,"studio-project-save","studio-project-download",output/"edited-mac-reopened.studio.json")
                assert (output/"edited-mac-reopened.studio.json").read_bytes()==edited.read_bytes()
                download(page,"native-game-export-button","native-game-export-file",output/"edited-mac.zip")
                with ZipFile(output/"edited-mac.zip") as z:
                    assert parse_document(z.read("project.json").decode())==parse_document(edited_native)
                evidence["mac_authored_edit_reopened_and_exported"]=True
                evidence["mac_edited_project_sha256"]=digest(edited)
                evidence["mac_edited_game_sha256"]=digest(output/"edited-mac.zip")
                assert evidence["previous_zip_equal"] and evidence["previous_native_files_equal"]
            if checkpoint is not None:evidence["mac_baseline_checkpoint_verified"]=True
            (output/"release-evidence.json").write_text(json.dumps(evidence,indent=2)+"\n")
            print(json.dumps(evidence,indent=2),flush=True)
            if old_files!=new_files:
                print("Actual native files differ from previously accepted game; full native playtest required before release.",flush=True)
        except BaseException:
            if "page" in locals() and page is not None:page.screenshot(path=str(output/"release-browser-failure.png"),timeout=20000)
            raise
        finally:
            browser.close()

if __name__=="__main__":
    qualify(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5],Path(sys.argv[6]) if len(sys.argv)>6 else None)


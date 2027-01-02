"""Re-export the actually authored complete Sternzeichen after native Use fix.

Run 53311266288 successfully authored all eight rooms, new painted cycles,
45 voices and exact desktop/mobile persistence. Native replay found a missing
two-noun preposition on the carried clue, not incorrect authored data.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_assets import inventory_use_sources,scummc_room_source
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

PROJECT_SHA="e3a66a7f3a3a903fd117d7f01278c3d9502ed3ce975dc0daa4498fd81dc6ce6b"
OLD_GAME_SHA="481d69b4bc889583a3072bfb2b2d8fa77faaa69ff5783b8f3439513ef60d5ccf"
def digest(path): return sha256(path.read_bytes()).hexdigest()

def verify(source,prior_game,prior_report,out):
    assert digest(source)==PROJECT_SHA and digest(prior_game)==OLD_GAME_SHA
    story,raw=parse_studio_project(source.read_text());model=parse_document(raw)
    report=json.loads(prior_report.read_text())
    assert report["passed"] and report["project_sha256"]==PROJECT_SHA and report["game_sha256"]==OLD_GAME_SHA and report["new_voiced_lines"]==45
    with ZipFile(prior_game) as archive: assert parse_document(archive.read("project.json").decode())==model
    sources=inventory_use_sources(model.rooms);room=next(r for r in model.rooms if r.name=="Kuppel")
    assert ("Kuppel","TallichtEvidence") in sources
    code=scummc_room_source(room,use_source_ids={item for owner,item in sources if owner==room.name},classic_presentation=model.classic_presentation)
    assert "case Preposition:" in code.split("    object TallichtEvidence {",1)[1].split("    object ",1)[0]
    out.mkdir(parents=True,exist_ok=True)
    expected_source=source.read_bytes()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);last_project=source;expected_game=None
        try:
            for name,width in [("das-letzte-sternzeichen",1440),("mobil",430)]:
                p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
                try:
                    p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
                    p.locator("#studio-project-file input[type=file]").set_input_files(str(last_project))
                    expect(p.locator("#story-change-report :is(input,textarea)").first).to_have_value("Gemeinsames Studio-Projekt geladen")
                    saved=out/f"{name}.studio.json";game=out/f"{name}.zip"
                    download(p,"studio-project-save","studio-project-download",saved)
                    assert saved.read_bytes()==expected_source
                    select_studio_tab(p,"Native Interaktionsabläufe")
                    download(p,"native-game-export-button","native-game-export-file",game)
                    with ZipFile(game) as archive: assert parse_document(archive.read("project.json").decode())==model
                    if expected_game is None:
                        expected_game=game.read_bytes()
                        assert digest(game)!=OLD_GAME_SHA,"Native Use correction must reach compiled export"
                    else: assert game.read_bytes()==expected_game
                    last_project=saved
                    print(f"{name}: preserved complete project {PROJECT_SHA}; corrected native game {digest(game)}",flush=True)
                except BaseException:
                    p.screenshot(path=str(out/f"{name}-failure.png"),timeout=20000);raise
                finally:p.context.close()
        finally:browser.close()
    report.update({"game_sha256":digest(out/"das-letzte-sternzeichen.zip"),"prior_complete_browser_authoring":{"run_id":53311266288,"job_id":165098910241,"evidence_artifact_id":18472282831,"game_sha256":OLD_GAME_SHA},"native_second_noun_preposition":True,"desktop_mobile_zip_equal":True,"ordinary_reopen_equal":True})
    (out/"sternzeichen-feedback-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report),flush=True)

if __name__=="__main__": verify(*map(Path,sys.argv[1:]))

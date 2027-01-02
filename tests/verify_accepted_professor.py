"""Verify already accepted #1093 Professor on the final shared Studio head.

The full authoring and 3 stock ScummVM replays are recorded in job
165092363603, run 53309161940. This test must never regenerate the game
or re-author the project: it checks ordinary load/save/reopen/export against
those exact previously accepted bytes, on desktop and mobile.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,os,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_role_voices import voice_targets
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

PROJECT_SHA='52319086d2e8c00170110bf78a01434335cc6d608a1879b565dd033ef1222d98'
GAME_SHA='b0a6695e5216c2d7db0340cef97adeaae0f6bf8cdab5e47c27029b6d4c5d6c4f'
PORTALS={'Door':'Archiv','Door2':'Cafe','Door3':'Diensttuere','Back2':'Ausgang','Back3':'Ausgang','Back4':'Ausgang'}

def digest(path): return sha256(path.read_bytes()).hexdigest()

def verify(source,accepted_game,out):
    assert digest(source)==PROJECT_SHA and digest(accepted_game)==GAME_SHA
    story,raw=parse_studio_project(source.read_text());model=parse_document(raw)
    assert {h.id:h.label for room in model.rooms for h in room.hotspots if h.exit_destination}==PORTALS
    targets=voice_targets(raw);assert len(targets)==35 and all(v.sound_id for v in targets)
    with ZipFile(accepted_game) as archive: assert parse_document(archive.read('project.json').decode())==model
    out.mkdir(parents=True,exist_ok=True)
    expected_source=source.read_bytes();expected_game=accepted_game.read_bytes()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=120000);last_project=source
        try:
            for name,width in [('desktop',1440),('mobil',430)]:
                p=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
                try:
                    p.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
                    p.locator('#studio-project-file input[type=file]').set_input_files(str(last_project))
                    expect(p.locator('#story-change-report :is(input,textarea)').first).to_have_value('Gemeinsames Studio-Projekt geladen')
                    saved=out/f'{name}.studio.json';game=out/f'{name}.zip'
                    download(p,'studio-project-save','studio-project-download',saved)
                    assert saved.read_bytes()==expected_source,(name,'canonical project',digest(saved))
                    select_studio_tab(p,'Native Interaktionsabläufe')
                    download(p,'native-game-export-button','native-game-export-file',game)
                    assert game.read_bytes()==expected_game,(name,'accepted native game',digest(game))
                    last_project=saved
                    print(f'{name}: ordinary Studio load/save/reopen/export equals exact accepted project/game {PROJECT_SHA} {GAME_SHA}',flush=True)
                except BaseException:
                    p.screenshot(path=str(out/f'{name}-failure.png'),timeout=20000)
                    raise
                finally:p.context.close()
        finally:browser.close()
    report={'passed':True,'project_sha256':PROJECT_SHA,'game_sha256':GAME_SHA,'prior_authoring_and_native_acceptance':{'run_id':53309161940,'job_id':165092363603,'game_artifact_id':18471835525,'evidence_artifact_id':18471213454},'ordinary_desktop_save_and_exact_export':True,'ordinary_mobile_reopen_and_exact_export':True,'new_authoring':False}
    (out/'professor-shared-head-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)

if __name__=='__main__':verify(*map(Path,sys.argv[1:]))

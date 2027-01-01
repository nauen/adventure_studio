"""Reopen the actual ordinary authored 30-line chapter and review two corrected shots."""
from pathlib import Path
from dataclasses import replace
from hashlib import sha256
from zipfile import ZipFile
import re, json,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import sequence_choices,sequence_steps,modify_sequence_step
from adventure_studio.studio_scene_block import prepare_scene_block,describe_block,selected_scene,build_staging_step
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND,ScreenOverlayStep,overlay_indices
from adventure_studio.studio_role_voices import voice_targets
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="67583da5ee6368378a737dc9fba56eb9c786f3307e7af15a8028398a5fb460b8"

def refit(source,assets,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text());old=parse_document(raw)
    old_voices=voice_targets(raw)
    assert len(old_voices)==30 and all(t.sound_id for t in old_voices)
    manifest=json.loads((assets/"decision-authoring-plan.json").read_text())
    for name,h in manifest["sources"].items():assert sha256((assets/name).read_bytes()).hexdigest()==h
    endings=[block for block in manifest["blocks"] if any(r["kind"]==SCREEN_OVERLAY_KIND for r in block["steps"])]
    assert len(endings)==2
    out.mkdir(parents=True,exist_ok=True)
    current=raw;final=out/"der-verschwundene-professor.studio.json";game=out/"der-verschwundene-professor.zip";mobile=out/"mobil.zip"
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
            open_project(source)
            for block in endings:
                identity=block["identity"]
                doc,scene=selected_scene(current,identity)
                room=next(r for r in doc.rooms if r.name==scene.room)
                pos=next(i for i,s in enumerate(scene.steps) if isinstance(s,ScreenOverlayStep))
                original_step=scene.steps[pos]
                row=next(r for r in block["steps"] if r["kind"]==SCREEN_OVERLAY_KIND)
                label=next(l for l,i in sequence_choices(current) if i==identity)
                step=build_staging_step(SCREEN_OVERLAY_KIND,None,None,None,None,row["seconds"],
                                        overlay_path=assets/row["source"],shot_room=room)
                assert (step.x,step.y,step.width,step.height,step.seconds,step.label)==(
                    original_step.x,original_step.y,original_step.width,original_step.height,original_step.seconds,original_step.label)
                used=set(room.pixels)|{i for h in room.hotspots for _,im in h.image_states() for i in im.pixels}
                idx=set(overlay_indices(step,room.palette,room.palette_cycles))
                assert idx<=used and len(idx)>100
                # Normal remove and reviewed insert of the corrected shot.
                # All 30 pre-existing voiced targets remain unchanged.
                select(p,"native-room",scene.room);expect(field("native-workspace-context")).to_have_value(scene.room)
                select(p,"native-condition-sequence",label)
                select(p,"native-action-step-pick",f"{pos+1}. {sequence_steps(current,identity)[pos]}")
                expect(field("native-action-step-selection")).to_have_value(re.compile(rf" / Schritt {pos+1}$"))
                p.locator("#native-action-replace").locator("..").get_by_role("button",name="Schritt entfernen",exact=True).click()
                expect(field("native-project-report")).to_have_value("Interaktionsablauf geändert und validiert")
                current=modify_sequence_step(current,identity,pos,"Entfernen")
                checked=prepare_scene_block(current,identity,pos,(step,))
                panel=p.locator("#studio-scene-block")
                if not p.locator("#scene-block-load").is_visible():panel.locator("button").first.press("Enter")
                click("scene-block-load");expect(field("scene-block-loaded")).to_have_value(label)
                select(p,"scene-block-position",f"{pos+1}. {sequence_steps(current,identity)[pos]}")
                select(p,"scene-block-kind",SCREEN_OVERLAY_KIND);fill("scene-block-duration",row["seconds"])
                p.locator("#scene-block-overlay input[type=file]").set_input_files(str(assets/row["source"]))
                expect(p.locator("#scene-block-overlay")).to_contain_text(row["source"])
                click("scene-block-add");expect(field("scene-block-list")).to_have_value(describe_block((step,)))
                expect(p.locator("#scene-block-overlay input[type=file]")).to_be_attached()
                click("scene-block-review")
                expect(field("scene-block-status")).to_have_value("1 Regieschritte geprüft. Noch nicht eingefügt.")
                expect(p.locator("#scene-block-shot-preview img")).to_be_visible()
                p.locator("#scene-block-shot-preview").screenshot(path=str(out/f"native-einstellung-{block['sequence']}.png"))
                click("scene-block-adopt")
                expect(field("scene-block-status")).to_have_value("Regieblock eingefügt. Für einen weiteren Block bitte Interaktion erneut laden.")
                current=checked.candidate
                print("Corrected original shot reviewed and adopted in normal Studio:",row["source"],len(idx),flush=True)
            download(p,"studio-project-save","studio-project-download",final)
            s,n=parse_studio_project(final.read_text());new=parse_document(n);expected=parse_document(current)
            assert s==story and new==expected
            assert voice_targets(n)==old_voices
            assert replace(new,interaction_sequences=old.interaction_sequences)==old
            for before,after in zip(old.interaction_sequences,new.interaction_sequences,strict=True):
                assert replace(after,steps=before.steps)==before
                for a,b in zip(before.steps,after.steps,strict=True):
                    if isinstance(a,ScreenOverlayStep):
                        assert isinstance(b,ScreenOverlayStep) and a.label==b.label
                    else:assert a==b
            print("Saved project retains all original and new 30 recordings, rooms and exact other actions.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            select(p,"native-room","Labor")
            label=next(l for l,i in sequence_choices(n) if i==endings[-1]["identity"])
            select(p,"native-condition-sequence",label)
            expect(field("native-action-steps")).to_have_value(re.compile("protect-original.png"))
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Ordinary save/reopen, unchanged voices and original rooms, exact desktop/mobile native export.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

def reexport(source, out):
    """Reuse the already normal-authored and palette-qualified project; no project repair."""
    assert sha256(source.read_bytes()).hexdigest()=="d8d67c885bdee7385c8b108c3db4b36dd52c62ac95a52cbba0720b6e0147904c"
    story, raw = parse_studio_project(source.read_text())
    model = parse_document(raw)
    voices = voice_targets(raw)
    assert len(voices)==30 and all(t.sound_id for t in voices)
    shots = [step for sequence in model.interaction_sequences for step in sequence.steps
             if isinstance(step, ScreenOverlayStep)]
    assert len(shots)==2 and all(step.is_fullscreen for step in shots)
    out.mkdir(parents=True,exist_ok=True)
    final=out/"der-verschwundene-professor.studio.json"
    game=out/"der-verschwundene-professor.zip"
    mobile=out/"mobil.zip"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        p=None
        def open_project(path,width):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(p.locator("#story-change-report :is(input,textarea)").first).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(source,1440)
            download(p,"studio-project-save","studio-project-download",final)
            assert final.read_bytes()==source.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(final,430)
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==model
            print("Exact normally authored project saved unchanged; corrected full-screen runtime export byte-identical desktop/mobile.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":
    if sys.argv[1]=="--reexport":
        reexport(*map(Path,sys.argv[2:]))
    else:
        refit(*map(Path,sys.argv[1:]))

"""Continue from the actual reviewed provider-authored checkpoint after palette repair."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from dataclasses import replace
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document,_align_costume_room_palettes
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from adventure_studio.studio_object_asset import object_image_request,bind_object_images,release_object_images
from adventure_studio.story_document import parse_story_document
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

CHECKPOINT_SHA="a26dea4df4d333915c0827df75a754eca06a17c1c8e20fa8faf3998adbd16a34"
M,LENS="MeridianChamber","ItemPolarisLens"

def author(checkpoint,assets,out,calls,prior_calls):
    assert sha256(checkpoint.read_bytes()).hexdigest()==CHECKPOINT_SHA
    story,raw=parse_studio_project(checkpoint.read_text());old=parse_document(raw)
    old_refs=parse_story_document(story).assets
    old_lens=next(h for r in old.rooms for h in r.hotspots if h.id==LENS)
    prior=json.loads("["+prior_calls.read_text().strip().replace("\n",",")+"]")
    assert len(prior)==3 and {x["identity"] for x in prior}=={M,"MeridianRoute",LENS}
    assert sha256(prior_calls.read_bytes()).hexdigest()=="c71f6f9f39eda13daa2e7500bd9c703cdde1f629cba16e2df8b238eb5ccd87dc"
    previous_room_hashes={r.name:sha256(r.pixels).hexdigest() for r in old.rooms}
    png=(assets/"polaris-lens.png").read_bytes()
    # Actual reproducer: the approved prior sprite used one of the COST
    # allocator's available slots. Nothing is silently changed on open.
    try:
        _align_costume_room_palettes(old)
    except ValueError as exc:
        assert "no free COST color slots" in str(exc)
    else:
        raise AssertionError("Expected the actual old palette conflict")
    fixed=prepare_full_object_artwork(raw,M,LENS,496,96,24,16,False,(png,),True)
    _align_costume_room_palettes(parse_document(fixed.project))
    assert old_lens.sprite_pixels!=next(h.sprite_pixels for r in parse_document(fixed.project).rooms for h in r.hotspots if h.id==LENS)
    out.mkdir(parents=True,exist_ok=True)
    (out/"prior-provider-calls.jsonl").write_bytes(prior_calls.read_bytes())
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=120000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def click(id_):p.locator("#"+id_).click()
        def accordion(id_,control):
            if not p.locator("#"+control).is_visible():p.locator("#"+id_+" button").first.press("Enter")
        def open_project(path,width=1440):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":width,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
        try:
            open_project(checkpoint)
            select(p,"native-room",M);expect(field("native-workspace-context")).to_have_value(M)
            select(p,"native-hotspot",LENS)
            accordion("full-object-art","full-object-art-load");click("full-object-art-load")
            expect(field("full-object-art-context")).to_have_value(f"{M} / {LENS}")
            accordion("object-image-brief","object-image-request-load")
            click("object-image-detach")
            expect(field("full-object-art-status")).to_have_value("Bildfreigabe aufgehoben; Grafik unverändert.")
            released=release_object_images(story,raw,M,LENS)
            click("full-object-art-load")
            expect(field("full-object-art-context")).to_have_value(f"{M} / {LENS}")
            click("object-image-request-load")
            expect(field("object-image-request")).to_have_value(object_image_request(released,raw,M,LENS,(496,96,24,16)))
            p.locator("#object-image-generate-confirm input[type=checkbox]").check()
            click("object-image-generate")
            expect(field("object-image-generate-status")).to_have_value(re.compile("Original-PNG erzeugt"))
            origin=field("object-image-origin").input_value()
            assert "kein Liveaufruf" in origin and origin.endswith(sha256(png).hexdigest())
            expect(p.locator("#object-image-crop input[type=checkbox]")).to_be_checked()
            expect(p.locator("#object-image-bind input[type=checkbox]")).to_be_checked()
            new_story=bind_object_images(released,fixed.project,M,LENS,(png,),origin)
            ref=parse_story_document(new_story).assets[-1]
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile("^1 Bildzustände auf gemeinsamer Fläche geprüft"))
            expect(field("object-image-approval")).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*"+ref.digest))
            p.locator("#full-object-art-preview").screenshot(path=str(out/"ItemPolarisLens-native-vorschau.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
            final=out/"das-letzte-sternzeichen.studio.json"
            download(p,"studio-project-save","studio-project-download",final)
            assert final.read_text()==canonical_studio_project(new_story,fixed.project)
            actual_story,actual_raw=parse_studio_project(final.read_text());actual=parse_document(actual_raw)
            assert actual_story==new_story
            assert actual==parse_document(fixed.project)
            for before,after in zip(old.rooms,actual.rooms,strict=True):
                assert before.pixels==after.pixels and before.palette==after.palette
                for h in before.hotspots:
                    if h.id!=LENS:assert h==next(q for q in after.hotspots if q.id==h.id)
            assert all(a in parse_story_document(actual_story).assets for a in old_refs if a.target_id!=LENS)
            assert old.costumes==actual.costumes and old.actors==actual.actors and old.room_cues==actual.room_cues
            assert old.sound_assets==actual.sound_assets and old.interaction_sequences==actual.interaction_sequences
            desktop=out/"das-letzte-sternzeichen.zip"
            download(p,"native-game-export-button","native-game-export-file",desktop)
            open_project(final,430)
            download(p,"studio-project-save","studio-project-download",out/"mobile.studio.json")
            assert (out/"mobile.studio.json").read_bytes()==final.read_bytes()
            download(p,"native-game-export-button","native-game-export-file",out/"mobile.zip")
            assert desktop.read_bytes()==(out/"mobile.zip").read_bytes()
            with ZipFile(desktop) as z:
                assert parse_document(z.read("project.json").decode())==actual
            logs=[json.loads(line) for line in calls.read_text().splitlines()]
            assert len(logs)==1 and logs[0]["identity"]==LENS and logs[0]["png_sha256"]==prior[1]["png_sha256"]
            report={"passed":True,"project_sha256":sha256(final.read_bytes()).hexdigest(),
                    "game_sha256":sha256(desktop.read_bytes()).hexdigest(),"source_sha256":CHECKPOINT_SHA,
                    "prior_provider_calls":prior,"provider_calls":logs,"live_provider":False,
                    "desktop_mobile_zip_equal":True,"prior_assets_preserved":True,
                    "costume_palette_repaired":True,"room_pixel_hashes":previous_room_hashes}
            (out/"meridian-evidence.json").write_text(json.dumps(report,indent=2)+"\n")
            print(json.dumps(report),flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"meridian-browser-failure.png"),timeout=20000)
            raise
        finally:
            browser.close()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))

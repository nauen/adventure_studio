"""Generate the actual room-image brief in the normal linked Studio."""
from pathlib import Path
from hashlib import sha256
import json,re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_ai_review import start_review,choices,check_selection
from adventure_studio.studio_scene_asset import scene_image_request
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="1e32c73ff08f77fde88543ade23fb188ee2bb91699b4122115b092c3efce7f1c"
ROOM="SignalArchiv"

def author(source,outline,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    draft,_=start_review(story,outline.read_text())
    labels=choices(draft)
    checked=check_selection(story,draft,[key for label,key in labels])
    new_story=checked.proposal.edit.story_json
    new_raw=compose_story_project(new_story,raw)
    expected=parse_document(new_raw)
    out.mkdir(parents=True,exist_ok=True)
    checkpoint=out/"funkarchiv-request-authoring.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        p=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
        try:
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"KI-Story-Regie")
            p.get_by_text("Für andere KI-Anbieter: JSON-Operationen importieren",exact=True).click()
            p.get_by_role("textbox",name="Deklarative Operations-JSON").fill(outline.read_text())
            p.get_by_role("button",name="JSON-Vorschlag deterministisch prüfen").click()
            result=p.locator("#story-ai-result textarea")
            expect(result).to_have_value(re.compile("Noch nichts übernommen"))
            for label,key in labels:
                p.locator("#story-ai-selection").get_by_role("checkbox",name=label,exact=True).check()
            p.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile("NOCH NICHT ÜBERNOMMEN"))
            p.get_by_role("button",name="Geprüfte Auswahl übernehmen").click()
            expect(result).to_have_value("Auswahl übernommen.")
            select_studio_tab(p,"Native Interaktionsabläufe");p.locator("#native-sync").click()
            expect(p.locator("#native-project-report :is(input,textarea)").first).to_have_value(re.compile("Story-Räume übernommen"))
            download(p,"studio-project-save","studio-project-download",checkpoint)
            actual_story,actual_raw=parse_studio_project(checkpoint.read_text())
            assert actual_story==new_story and parse_document(actual_raw)==expected
            for r in old.rooms:
                current=next(room for room in expected.rooms if room.name==r.name)
                assert current.pixels==r.pixels and current.palette[:len(r.palette)]==r.palette
            select(p,"native-room",ROOM)
            expect(p.locator("#native-workspace-context :is(input,textarea)").first).to_have_value(ROOM)
            p.locator("#scene-artwork button").first.press("Enter")
            p.locator("#scene-artwork-load").click()
            expect(p.locator("#scene-artwork-context :is(input,textarea)")).to_have_value(ROOM)
            p.locator("#scene-image-brief button").first.press("Enter")
            field=p.locator("#scene-image-request textarea")
            want=scene_image_request(actual_story,actual_raw,ROOM)
            expect(field).to_have_value(want)
            request=json.loads(want)
            assert request["visible_stage_height"]==144 and request["normal_gameplay_viewport_width"]==320
            assert request["scene_id"]==ROOM and request["objects"][0]["id"]=="ItemCallCard"
            assert request["objects"][0]["native_initial_anchor"]==[144,88]
            (out/"funkarchiv-image-request.json").write_text(field.input_value(),encoding="utf-8")
            p.locator("#scene-image-brief").screenshot(path=str(out/"funkarchiv-story-bildauftrag.png"))
            print("Actual new room and required call-sign puzzle in the regular Story; image brief issued by Studio for that actual room and normal visible playfield.",flush=True)
        except BaseException:
            p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:p.context.close();browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

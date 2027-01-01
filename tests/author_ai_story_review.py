"""Apply an AI-authored connected narrative in the ordinary linked Studio."""
from pathlib import Path
from hashlib import sha256
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_ai_review import start_review,choices,change_field,check_selection,validate_linked_review
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_sequences import compose_story_project
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="225e3199030344620634e8fe46d243a35c1ee16bb091756d93e3e1773812e1da"
RESULT="Funkmeldung gesendet. Die Faehre bestaetigt den sicheren Kurs."
HUT="WatchHut";KAI="StartKai";CABIN="GoalKajute"
def author(source,proposal,output):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    draft,_=start_review(story,proposal.read_text())
    labels=choices(draft)
    selected=[key for label,key in labels[:-1]]
    revised=change_field(draft,"7","title",RESULT)
    checked=check_selection(story,revised,selected)
    expected=checked.proposal.edit.story_json
    validate_linked_review(checked.proposal,raw,True)
    base=parse_document(compose_story_project(expected,raw))
    assert base.rooms[0].name==HUT
    output.mkdir(parents=True,exist_ok=True)
    target=output/"funkwache-review-authoring.studio.json"
    before=output/"funkwache-preview-only-authoring.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        p=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
        p.set_default_timeout(60000)
        try:
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"KI-Story-Regie")
            result=p.locator("#story-ai-result textarea")
            p.get_by_text("Für andere KI-Anbieter: JSON-Operationen importieren",exact=True).click()
            p.get_by_role("textbox",name="Deklarative Operations-JSON").fill(proposal.read_text())
            p.get_by_role("button",name="JSON-Vorschlag deterministisch prüfen").click()
            expect(result).to_have_value(re.compile("Noch nichts übernommen"))
            download(p,"studio-project-save","studio-project-download",before)
            ss,rr=parse_studio_project(before.read_text())
            assert ss==story and parse_document(rr)==old
            grid=p.locator("#story-ai-selection")
            for label,key in labels[8:10]:
                grid.get_by_role("checkbox",name=label,exact=True).check()
            p.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile("^Auswahl nicht übernommen:"))
            for label,key in labels[:8]:
                grid.get_by_role("checkbox",name=label,exact=True).check()
            expect(grid.get_by_role("checkbox",name=labels[-1][0],exact=True)).not_to_be_checked()
            p.get_by_text("Ein vorgeschlagenes Feld bearbeiten",exact=True).click()
            select(p,"story-ai-entry",labels[7][0]);select(p,"story-ai-field","title")
            editor=p.locator("#story-ai-value :is(input,textarea)").first
            expect(editor).to_have_value("Funkmeldung gesendet. Die Faehre ist sicher.")
            editor.fill(RESULT);editor.press("Tab")
            p.get_by_role("button",name="Feldwert im Entwurf ändern").click()
            expect(result).to_have_value(re.compile("Entwurf geändert"))
            p.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*Startszene geändert: StartKai → WatchHut[\s\S]*Spielziel geändert: Hafenkarte → Funkruf"))
            p.locator("#story-ai-result").screenshot(path=str(output/"KI-Spielentwurf.png"))
            p.get_by_role("button",name="Geprüfte Auswahl übernehmen").click()
            expect(result).to_have_value("Auswahl übernommen.")
            select_studio_tab(p,"Native Interaktionsabläufe")
            p.locator("#native-sync").click()
            expect(p.locator("#native-project-report :is(input,textarea)").first).to_have_value(re.compile("Story-Räume übernommen"))
            download(p,"studio-project-save","studio-project-download",target)
            ss,rr=parse_studio_project(target.read_text())
            actual=parse_document(rr)
            assert ss==expected and actual==base
            model=parse_story_document(ss)
            assert model.starting_scene_id==HUT and model.final_puzzle_id=="Funkruf"
            assert next(scene.title for scene in model.scenes if scene.id==CABIN)=="Kajute"
            assert (actual.costumes,actual.actors,actual.sound_assets,actual.dialogue_voice_cues)==(old.costumes,old.actors,old.sound_assets,old.dialogue_voice_cues)
            originals={r.name:r for r in old.rooms};new={r.name:r for r in actual.rooms}
            for name in originals:
                assert new[name].pixels==originals[name].pixels
                assert new[name].palette[:len(originals[name].palette)]==originals[name].palette
                assert new[name].palette[len(originals[name].palette):]==((245,100,60),)
            print("Actual AI outline: start, new puzzle, portable clue, return and final goal adopted in one reviewed Story; original native media retained.",flush=True)
        except BaseException:
            p.screenshot(path=str(output/"review-failure.png"),timeout=20000)
            raise
        finally:
            p.context.close();browser.close()

if __name__=="__main__":author(*(Path(s) for s in sys.argv[1:]))

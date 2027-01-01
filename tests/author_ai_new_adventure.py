"""Create the independent observatory project and its real image briefs in Studio."""
from pathlib import Path
from hashlib import sha256
import re,sys,json
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_ai_review import start_new_review,choices,change_field,check_new_selection,field_value
from adventure_studio.studio_new_project import new_story_project
from adventure_studio.studio_scene_asset import scene_image_request
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab

SOURCE_SHA="2d0b1266ba8fc93ed8c30a23852d6d7200104f06bfc9f33a29d9789caa9e759b"
FENNA_LINE="Noch ist der Komet zu sehen. Nimm die Kurbel, Mara, damit wir die Kuppel öffnen, bevor die Wolken kommen."
WORKROOM_DESCRIPTION="Altes Bergobservatorium. Warmer Werkstattraum mit Messinstrumenten und einer geschlossenen Kuppeltür rechts. Neben der Werkbank bleibt eine freie, gut beleuchtete Stellfläche für die separat animierte Fenna. Fenster zeigen die violette Sturmnacht."
IDEA="Das letzte Sternzeichen: Mara und Fenna müssen ein Bergobservatorium vor dem Wolkenbruch wieder in Betrieb nehmen. Die Kurbel öffnet die Kuppeltür, eine Sternscheibe richtet das Teleskop auf den seltenen Kometen. Eigenständiges Abenteuer mit Werkraum und Sternkuppel, keine alte Handlung übernehmen."

def author(source,outline,out):
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    previous_story,previous_raw=parse_studio_project(source.read_text())
    previous=parse_document(previous_raw)
    out.mkdir(parents=True,exist_ok=True)
    target=out/"sternzeichen-new-authoring.studio.json"
    old=out/"vorheriges-projekt-unveraendert.studio.json"
    draft,_=start_new_review(outline.read_text())
    labels=choices(draft)
    selected=[key for _,key in labels[:-1]]
    edited=change_field(draft,"2","title","Sternkuppel")
    edited=change_field(edited,"1","description",WORKROOM_DESCRIPTION)
    edited=change_field(edited,"5","text",FENNA_LINE)
    approved=check_new_selection(edited,selected)
    expected=new_story_project(approved.proposal.edit.story_json,previous_raw,True,True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        p=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
        try:
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(source))
            expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            p.locator("#new-adventure button").first.press("Enter")
            p.locator("#new-adventure-hero input[type=checkbox]").check()
            p.locator("#new-adventure-style input[type=checkbox]").check()
            p.locator("#new-adventure-ai button").first.press("Enter")
            box=p.locator("#new-adventure-ai")
            p.locator("#new-story-ai-request textarea").fill(IDEA)
            box.get_by_text("Deklarativen Neuentwurf importieren",exact=True).click()
            p.locator("#new-story-ai-json textarea").fill(outline.read_text())
            p.locator("#new-story-ai-import").click()
            result=p.locator("#new-story-ai-result textarea")
            expect(result).to_have_value(re.compile("Noch nichts übernommen"))
            grid=p.locator("#new-story-ai-selection")
            for label,key in labels[:-2]:grid.get_by_role("checkbox",name=label,exact=True).check()
            box.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile("Auswahl nicht übernommen"))
            grid.get_by_role("checkbox",name=labels[-2][0],exact=True).check()
            expect(grid.get_by_role("checkbox",name=labels[-1][0],exact=True)).not_to_be_checked()
            box.get_by_text("Ein vorgeschlagenes Feld bearbeiten",exact=True).click()
            select(p,"new-story-ai-entry",labels[2][0]);select(p,"new-story-ai-field","title")
            editor=p.locator("#new-story-ai-value :is(input,textarea)").first
            expect(editor).to_have_value("Kuppelsaal")
            editor.fill("Sternkuppel");editor.press("Tab")
            box.get_by_role("button",name="Feldwert im Entwurf ändern").click()
            expect(result).to_have_value(re.compile("Entwurf geändert"))
            for idx,key,value in ((1,"description",WORKROOM_DESCRIPTION),(5,"text",FENNA_LINE)):
                select(p,"new-story-ai-entry",labels[idx][0]);select(p,"new-story-ai-field",key)
                editor=p.locator("#new-story-ai-value :is(input,textarea)").first
                # Wait until the value of the newly selected entity/field
                # is actually loaded, then edit it, not the preceding field.
                expect(editor).to_have_value(field_value(draft,str(idx),key))
                editor.fill(value);editor.press("Tab")
                expect(editor).to_have_value(value)
                box.get_by_role("button",name="Feldwert im Entwurf ändern").click()
                expect(result).to_have_value(re.compile("Entwurf geändert"))
                box.get_by_role("button",name="Auswahl prüfen",exact=True).click()
                expect(result).to_have_value(re.compile(re.escape(value)))
            box.get_by_role("button",name="Auswahl prüfen",exact=True).click()
            expect(result).to_have_value(re.compile(r"NOCH NICHT ÜBERNOMMEN[\s\S]*Werkraum[\s\S]*AimTelescope"))
            p.locator("#new-story-ai-result").screenshot(path=str(out/"sternzeichen-gepruefter-entwurf.png"))
            download(p,"new-story-ai-apply","new-story-ai-download",target)
            expect(result).to_have_value(re.compile("Geprüftes separates KI-Projekt erstellt"))
            assert target.read_text()==expected
            download(p,"studio-project-save","studio-project-download",old)
            assert old.read_bytes()==source.read_bytes()
            ss,rr=parse_studio_project(target.read_text());new=parse_document(rr)
            story=parse_story_document(ss)
            assert (story.starting_scene_id,story.final_puzzle_id)==("Werkraum","AimTelescope")
            assert set(r.name for r in new.rooms)=={"Werkraum","Kuppel"}
            assert set(r.name for r in new.rooms).isdisjoint(r.name for r in previous.rooms)
            assert new.ego_costume==previous.ego_costume
            assert len(new.actors)==1 and new.actors[0].room=="Werkraum"
            assert new.actors[0].id=="SpeakerFenna" and new.actors[0].costume=="DialogueFigure"
            assert {c.name for c in new.costumes}=={previous.ego_costume,"DialogueFigure"}
            assert next(c for c in new.costumes if c.name==new.ego_costume)==next(c for c in previous.costumes if c.name==previous.ego_costume)
            assert not new.sound_assets and not story.assets
            assert not any(p.id=="FirstGoal" for p in story.puzzles)
            all_old=p.context;all_old.close()
            p=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(target))
            expect(p.locator("#story-change-report textarea")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
            for idx,name in enumerate(("Werkraum","Kuppel")):
                select(p,"native-room",name)
                expect(p.locator("#native-workspace-context :is(input,textarea)").first).to_have_value(name)
                if not idx:p.locator("#scene-artwork button").first.press("Enter")
                p.locator("#scene-artwork-load").click()
                expect(p.locator("#scene-artwork-context :is(input,textarea)").first).to_have_value(name)
                if not idx:p.locator("#scene-image-brief button").first.press("Enter")
                request=p.locator("#scene-image-request textarea")
                want=scene_image_request(ss,rr,name);expect(request).to_have_value(want)
                (out/f"{name}-image-request.json").write_text(request.input_value(),encoding="utf-8")
                p.locator("#scene-image-brief").screenshot(path=str(out/f"{name}-bildauftrag.png"))
            print("New AI Story reviewed on an empty draft, independently downloaded, old project byte-identical; actual new image briefs from reopened Studio.",flush=True)
        except BaseException:
            p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:p.context.close();browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

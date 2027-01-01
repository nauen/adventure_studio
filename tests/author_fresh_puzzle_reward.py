"""Normal Studio authoring of a portable chest reward and the new harbor goal."""
from pathlib import Path
from hashlib import sha256
from dataclasses import fields
from zipfile import ZipFile
import re,sys
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import change_puzzle,add_puzzle_reward,add_local_puzzle
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_object_image_walk_point import set_object_image_walk_point
from gradio_browser_lighthouse import click_image_pixel,visible_preview
from adventure_studio.studio_full_object_artwork import prepare_full_object_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from adventure_studio.scumm_assets import initially_hidden_objects

KAI,ROOM,ITEM,PUZZLE,OBJECT="StartKai","GoalKajute","ItemLogbuch","Logbuch","DoorLocalLogbuch"
SOURCE_SHA="716f097ed461fad8d29303816565998020b71bd21572363d236106acc4f6b172"
CHESS="Das Logbuch ist trocken. Ich habe es rechtzeitig gefunden."
CHEST="Das Logbuch ist trocken. Ich muss den Kurs an der Hafenkarte pruefen."
REWARD_NAME="Vaters Logbuch"
REWARD_DESC="Vaters letzte Kursangaben und die Untiefen vor dem Hafen."
CHART="DoorLocalHafenkarte"
CHART_NAME="Hafenkarte"
CHART_DESC="Zwei Rinnen fuehren zum Hafen. Vaters Logbuch verrat den sicheren Kurs."
END="Die rote Rinne ist sicher. Fenna kann jetzt die Faehre warnen."

def author(source,output,book,map_state):
    output.mkdir(parents=True,exist_ok=True)
    assert sha256(source.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    expected_story=change_puzzle(story,PUZZLE,CHEST,("ItemSchluessel",)).story_json
    expected_story=add_puzzle_reward(expected_story,PUZZLE,ITEM,REWARD_NAME,REWARD_DESC).story_json
    expected_story=add_local_puzzle(expected_story,KAI,"Hafenkarte",CHART_NAME,CHART_DESC,END,ITEM,True).story_json
    expected_base=compose_story_project(expected_story,raw)
    expected_raw=prepare_full_object_artwork(expected_base,ROOM,ITEM,184,64,16,16,False,(book.read_bytes(),)).project
    expected_raw=prepare_full_object_artwork(expected_raw,KAI,CHART,152,96,32,32,True,(map_state.read_bytes(),)).project
    for number in (1,2):
        expected_raw=set_object_image_walk_point(expected_raw,KAI,CHART,number,(168,126))
    expected=parse_document(expected_raw)
    actual=output/"die-letzte-nachtwache.studio.json"
    game=output/"die-letzte-nachtwache.zip";mobile=output/"mobil.zip"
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
        def confirm(button,preview_marker):
            button.click()
            expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU[\\s\\S]*"+re.escape(preview_marker)))
            p.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
            expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN[\\s\\S]*"+re.escape(preview_marker)))
        def puzzle(title):
            p.get_by_role("combobox",name="Rätsel",exact=True).click()
            p.get_by_role("option",name=title,exact=True).click()
            expect(p.get_by_role("textbox",name="Rätseltitel",exact=True)).to_have_value(title)
        def room(name):
            select(p,"native-room",name);expect(field("native-workspace-context")).to_have_value(name)
        def art(room_name,obj,x,y,w,h,from_room,source):
            room(room_name);select(p,"native-hotspot",obj)
            click("full-object-art-load");expect(field("full-object-art-context")).to_have_value(f"{room_name} / {obj}")
            for name,v in (("x",x),("y",y),("width",w),("height",h)):fill("full-object-art-"+name,v)
            p.locator("#full-object-art-base input").set_checked(from_room)
            p.locator("#full-object-art-files input[type=file]").set_input_files(str(source))
            click("full-object-art-review")
            expect(field("full-object-art-status")).to_have_value(re.compile(f"^{2 if from_room else 1} Bildzustände auf gemeinsamer Fläche geprüft"))
            p.locator("#full-object-art-preview").screenshot(path=str(output/f"{obj}-studio.png"))
            click("full-object-art-adopt");expect(field("full-object-art-status")).to_have_value("Bildfläche und Zustände übernommen.")
        try:
            open_project(source);select_studio_tab(p,"Rätsel")
            puzzle(CHESS)
            p.get_by_role("textbox",name="Rätseltitel",exact=True).fill(CHEST)
            confirm(p.get_by_role("button",name="Rätseländerung prüfen",exact=True),"geändert: puzzle Logbuch")
            puzzle(CHEST)
            p.locator("#story-puzzle-reward button").first.press("Enter")
            fill("story-puzzle-reward-id",ITEM);fill("story-puzzle-reward-name",REWARD_NAME)
            fill("story-puzzle-reward-description",REWARD_DESC)
            confirm(p.locator("#story-puzzle-reward-preview"),"Belohnung nach Rätsel Logbuch")
            select_studio_tab(p,"Gegenstände")
            select(p,"story-item-select","Vaters Logbuch (GoalKajute)")
            expect(field("story-item-giver")).to_have_value(re.compile("Rätsel lösen:"))
            select_studio_tab(p,"Rätsel")
            p.locator("#story-new-local-puzzle button").first.press("Enter")
            select(p,"story-local-puzzle-room","Kai")
            fill("story-local-puzzle-id","Hafenkarte");fill("story-local-puzzle-name",CHART_NAME)
            fill("story-local-puzzle-description",CHART_DESC);fill("story-local-puzzle-title",END)
            select(p,"story-local-puzzle-key","Vaters Logbuch (Kajute)")
            p.locator("#story-local-puzzle-final input[type=checkbox]").check()
            confirm(p.locator("#story-local-puzzle-preview"),"Spielziel geändert: Logbuch → Hafenkarte")
            expect(field("story-change-report")).to_have_value(re.compile("solve:Logbuch[\\s\\S]*solve:Hafenkarte"))
            select_studio_tab(p,"Native Interaktionsabläufe");click("native-sync")
            expect(field("native-project-report")).to_have_value(re.compile("Story-Räume übernommen"))
            intermediate=output/"reward-authoring.studio.json"
            download(p,"studio-project-save","studio-project-download",intermediate)
            ss,rr=parse_studio_project(intermediate.read_text())
            assert ss==expected_story and parse_document(rr)==parse_document(expected_base)
            print("Actual new puzzle reward and downstream goal saved; no manual Story JSON.",flush=True)
            open_project(intermediate);select_studio_tab(p,"Native Interaktionsabläufe")
            room(ROOM);select(p,"native-hotspot",ITEM)
            p.locator("#full-object-art button").first.press("Enter")
            art(ROOM,ITEM,184,64,16,16,False,book)
            art(KAI,CHART,152,96,32,32,True,map_state)
            for number in (1,2):
                select(p,"native-object-walk-image",f"Bild {number}")
                view=visible_preview(p,"native-object-walk-preview")
                p.wait_for_function("document.querySelector('#native-object-walk-preview img')?.naturalWidth === 640")
                click_image_pixel(p,view,168,126)
                expect(field("native-object-walk-point")).to_have_value(f"Bild {number}: 168, 126")
            download(p,"studio-project-save","studio-project-download",actual)
            ss,rr=parse_studio_project(actual.read_text());new=parse_document(rr)
            assert ss==expected_story
            if new!=expected:
                print("Unexpected native fields:",[f.name for f in fields(new) if getattr(new,f.name)!=getattr(expected,f.name)],flush=True)
                raise AssertionError("Browser authoring differs from reviewed project.")
            assert (new.actors,new.costumes,new.sound_assets,new.room_cues,new.dialogue_voice_cues)==(old.actors,old.costumes,old.sound_assets,old.room_cues,old.dialogue_voice_cues)
            before={r.name:r for r in old.rooms};after={r.name:r for r in new.rooms}
            for name,obj in ((KAI,"Door"),(ROOM,OBJECT),(ROOM,"Back2")):
                assert next(h for h in before[name].hotspots if h.id==obj)==next(h for h in after[name].hotspots if h.id==obj)
            for name in before:assert before[name].pixels==after[name].pixels
            assert ITEM in initially_hidden_objects(after[ROOM])
            assert next(h for h in after[ROOM].hotspots if h.id==ITEM).object_background_key==0
            print("Original artwork, source chest, back passage, key, speakers and audio preserved; actual portable book and chart authored.",flush=True)
            download(p,"native-game-export-button","native-game-export-file",game)
            open_project(actual,430);select_studio_tab(p,"Gegenstände")
            select(p,"story-item-select","Vaters Logbuch (GoalKajute)")
            expect(field("story-item-giver")).to_have_value(re.compile("Rätsel lösen:"))
            select_studio_tab(p,"Native Interaktionsabläufe")
            download(p,"native-game-export-button","native-game-export-file",mobile)
            assert game.read_bytes()==mobile.read_bytes()
            with ZipFile(game) as z:assert parse_document(z.read("project.json").decode())==new
            print("Exact chained puzzle desktop/mobile exports identical.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(output/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*(Path(s) for s in sys.argv[1:]))

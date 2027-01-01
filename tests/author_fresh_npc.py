"""Author a real fresh Story and its first NPC conversation using only Studio controls."""
import os,re,sys
from pathlib import Path
from playwright.sync_api import expect,sync_playwright
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_service import add_npc_conversation,change_item_giver
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import compose_story_project
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab

VALUES=("Die letzte Nachtwache","Mara muss vor dem Sturm das Logbuch der Nachtwache sichern.",
        "Kai","Fenna wartet am Kai.","Kajute","Das Logbuch der Nachtwache liegt an Bord.",
        "Schluessel","Er oeffnet das Hafenboot.","Das Logbuch ist gerettet.")
START="StartKai"
KEY="ItemSchluessel"
NPC=("Fenna","Fenna","Fenna bewacht das Hafenboot.","Mara! Hol das Logbuch. Hier ist Vaters Schluessel.")

def author(output):
    output.mkdir(parents=True,exist_ok=True)
    seed=output/"nachtwache-neu.studio.json";saved=output/"nachtwache-dialog-authoring.studio.json"
    initial=new_adventure(*VALUES)
    first,raw=parse_studio_project(initial)
    expect_story=add_npc_conversation(first,START,*NPC).story_json
    expect_story=change_item_giver(expect_story,KEY,"Fenna").story_json
    want_native=compose_story_project(expect_story,raw)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000)
        page=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
        page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
        def field(id_):return page.locator(f"#{id_} :is(input,textarea)").first
        def fill(id_,v):
            f=field(id_);f.fill(str(v));f.press("Tab")
        panel=page.locator("#new-adventure");panel.locator("button").first.press("Enter")
        fields=("chapter","synopsis","start","start-description","goal","goal-description","item","item-description","ending")
        for key,value in zip(fields,VALUES):fill("new-adventure-"+key,value)
        download(page,"new-adventure-create","new-adventure-download",seed)
        ss,rr=parse_studio_project(seed.read_text());assert ss==first and parse_document(rr)==parse_document(raw)
        assert not parse_story_document(ss).characters and not parse_story_document(ss).dialogues
        page.locator("#studio-project-file input[type=file]").set_input_files(str(seed))
        expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
        select_studio_tab(page,"Dialogzeilen")
        panel=page.locator("#story-new-npc");panel.locator("button").first.press("Enter")
        select(page,"story-new-npc-room","Kai")
        for key,v in zip(("id","name","description","opening"),NPC):fill("story-new-npc-"+key,v)
        page.locator("#story-new-npc-preview").click()
        expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU"))
        panel.screenshot(path=str(output/"neue-gespraechsfigur.png"))
        page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
        expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN"))
        select_studio_tab(page,"Gegenstände")
        select(page,"story-item-select","Schluessel (StartKai)")
        select(page,"story-item-giver","Fenna")
        page.locator("#story-item-giver-save").click()
        expect(field("story-change-report")).to_have_value(re.compile("^VORSCHAU"))
        page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
        expect(field("story-change-report")).to_have_value(re.compile("^ÜBERNOMMEN"))
        download(page,"studio-project-save","studio-project-download",saved)
        ss,rr=parse_studio_project(saved.read_text())
        assert ss==expect_story and parse_document(rr)==parse_document(want_native)
        print("Actual fresh ordinary Story checkpoint with first NPC, conversation and gift:",saved.name,flush=True)
        browser.close()

if __name__=="__main__":author(Path(sys.argv[1]))

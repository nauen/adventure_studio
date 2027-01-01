"""Finish the actual independently reviewed Sternzeichen NPC placement and visible talk binding."""
from pathlib import Path
from hashlib import sha256
from adventure_studio.studio_project import parse_studio_project,canonical_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import move_actor,set_actor_talk_target
from gradio_browser_lighthouse import visible_preview,click_image_pixel
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
from playwright.sync_api import expect,sync_playwright
from dataclasses import replace
import re,sys

SOURCE_SHA="a79fe688ad197ec12015e2d52d14ffcd788055a68292b7845b99ac171f9a9d7f"
A="ChartArchive";ACTOR="SpeakerJonas";COSTUME="JonasOriginal"
def author(src,out):
    assert sha256(src.read_bytes()).hexdigest()==SOURCE_SHA
    story,raw=parse_studio_project(src.read_text());old=parse_document(raw)
    assert len(old.rooms)==4 and all(room.authored_background for room in old.rooms)
    assert old.ego_costume=="MaraOriginal" and len(next(c for c in old.costumes if c.name==COSTUME).frames)==28
    out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox"])
        expect.set_options(timeout=90000);p=None
        def field(id_):return p.locator(f"#{id_} :is(input,textarea)").first
        def click(id_):p.locator("#"+id_).click()
        def open_project(path):
            nonlocal p
            if p is not None:p.context.close()
            p=browser.new_page(viewport={"width":1440,"height":930},accept_downloads=True)
            p.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
            p.locator("#studio-project-file input[type=file]").set_input_files(str(path))
            expect(field("story-change-report")).to_have_value("Gemeinsames Studio-Projekt geladen")
            select_studio_tab(p,"Native Interaktionsabläufe")
        def save(path,want):
            download(p,"studio-project-save","studio-project-download",path)
            ss,rr=parse_studio_project(path.read_text())
            assert ss==story and path.read_text()==canonical_studio_project(story,want)
            assert parse_document(rr)==parse_document(want)
            print("Actual canonical Studio actor checkpoint:",path.name,sha256(path.read_bytes()).hexdigest(),flush=True)
            return rr
        try:
            open_project(src)
            select(p,"native-room",A)
            expect(field("native-workspace-context")).to_have_value(A)
            select(p,"native-placement-actor",ACTOR)
            expect(field("native-placement-room")).to_have_value(A)
            expect(field("native-placement-x")).to_have_value("185")
            expect(field("native-placement-y")).to_have_value("132")
            select(p,"native-placement-direction","W")
            view=visible_preview(p,"native-placement-preview")
            p.wait_for_function("document.querySelector('#native-placement-preview img')?.naturalWidth === 320")
            click_image_pixel(p,view,236,132)
            expect(field("native-placement-x")).to_have_value("236")
            expect(field("native-placement-y")).to_have_value("132")
            expect(field("native-placement-direction")).to_have_value("W")
            p.locator("#native-placement-preview").screenshot(path=str(out/"jonas-positionsentwurf.png"))
            click("native-placement-save")
            summary=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(summary).to_have_value(re.compile(r"SpeakerJonas: JonasOriginal in ChartArchive bei \(236, 132\), W"))
            placed=out/"jonas-position.studio.json"
            raw=save(placed,move_actor(raw,ACTOR,A,236,132,"W"))
            open_project(placed)
            select(p,"native-room",A);expect(field("native-workspace-context")).to_have_value(A)
            select(p,"native-action-actor",ACTOR)
            select(p,"native-hotspot","Jonas")
            expect(field("native-action-actor")).to_have_value(ACTOR)
            expect(field("native-hotspot")).to_have_value("Jonas")
            expect(field("native-workspace-context")).to_have_value(A)
            click("native-actor-talk-save")
            summary=p.get_by_role("textbox",name="Actors im Projekt",exact=True)
            expect(summary).to_have_value(re.compile(r"SpeakerJonas: JonasOriginal in ChartArchive bei \(236, 132\), W → Talk: Jonas"))
            summary.screenshot(path=str(out/"jonas-dialogbindung.png"))
            final=out/"sternzeichen-media-authoring.studio.json"
            raw=save(final,set_actor_talk_target(raw,ACTOR,A,"Jonas"))
            new=parse_document(raw)
            assert replace(new,actors=old.actors)==old
            open_project(final)
            expect(p.get_by_role("textbox",name="Actors im Projekt",exact=True)).to_have_value(re.compile("Talk: Jonas"))
            copy=out/"reopened-sternzeichen-media.studio.json"
            download(p,"studio-project-save","studio-project-download",copy)
            assert final.read_bytes()==copy.read_bytes()
            (out/"project-sha256.txt").write_text(sha256(final.read_bytes()).hexdigest()+"\n")
            print("All ordinary media retained; actual visible NPC is placed and bound after normal reopen.",flush=True)
        except BaseException:
            if p is not None:p.screenshot(path=str(out/"studio-failure.png"),timeout=20000)
            raise
        finally:browser.close()

if __name__=="__main__":author(*map(Path,sys.argv[1:]))

"""Create and paint an optional new harbor-boat scene entirely in Studio."""
from pathlib import Path
import os
import re
import sys
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import add_connected_scene
from adventure_studio.studio_sequences import compose_story_project, author_exit_position, author_room_walkbox, author_story_subtitles
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_scene_artwork import prepare_scene_artwork
from author_lighthouse_chapter import select
from gradio_browser_v6_costume_preload import download
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection

SCENE = ("Harbor","BoatCabin","Fennas Hafenboot","Die Kajüte des Hafenboots.","Hafenboot betreten","OldTelescope","Vaters Fernrohr","Vater hat die sichere Fahrrinne auf seiner Karte rot markiert.",222,62)
CORNERS = "10,111; 629,111; 629,141; 10,141"
SOURCE = Path(__file__).resolve().parents[1]/"examples/lighthouse_chapter/boat-cabin-original.png"

def author(source, output):
    output.mkdir(parents=True,exist_ok=True)
    s,r=parse_studio_project(source.read_text())
    original=parse_document(r)
    proposal=add_connected_scene(s,*SCENE)
    expected=compose_story_project(proposal.story_json,r)
    expected=author_exit_position(expected,"Harbor","DoorRouteEnterBoatCabin",55,96,arrival_position=(94,125))
    expected=author_exit_position(expected,"BoatCabin","BackRouteEnterBoatCabin",91,80,arrival_position=(65,122))
    expected=author_room_walkbox(expected,"BoatCabin",1,CORNERS)
    expected=author_story_subtitles(expected,"BoatCabin",SpeechPlacement(160,18,"center",304))
    expected=prepare_scene_artwork(expected,"BoatCabin",SOURCE.read_bytes(),144,["BackRouteEnterBoatCabin","OldTelescope"]).project
    expected=prepare_scene_artwork(expected,"Harbor",None,144,["DoorRouteEnterBoatCabin"]).project
    expected_model=parse_document(expected)
    target=output/"das-geheimnis-des-leuchtturms.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        for width,project in ((1440,source),(430,target)):
            page=browser.new_page(viewport={'width':width,'height':930},accept_downloads=True)
            page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
            page.locator('#studio-project-file input[type=file]').set_input_files(str(project))
            story_report=page.locator('#story-change-report textarea')
            expect(story_report).to_have_value('Gemeinsames Studio-Projekt geladen')
            if width==1440:
                select_studio_tab(page,"Szenen")
                select(page,"story-scene-select","Hafen")
                panel=page.locator("#story-new-scene")
                panel.locator("button").first.press("Enter")
                for name,value in zip(("id","title","description","exit","prop-id","prop-title","prop-description","prop-x","prop-y"),SCENE[1:]):
                    field=panel.locator(f"#story-new-scene-{name} textarea, #story-new-scene-{name} input").first
                    field.fill(str(value))
                panel.locator("#story-new-scene-preview").click()
                expect(story_report).to_have_value(re.compile(r"VORSCHAU[\s\S]*scene BoatCabin[\s\S]*puzzle EnterBoatCabin"))
                page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
                expect(story_report).to_have_value(re.compile(r"ÜBERNOMMEN:[\s\S]*scene BoatCabin"))
                select_studio_tab(page,"Native Interaktionsabläufe")
                native_report=page.locator("#native-project-report textarea, #native-project-report input").first
                page.locator("#native-sync").click()
                expect(native_report).to_have_value(re.compile("Story-Räume übernommen"))
                def room(name):
                    select(page,"native-room",name)
                    expect(page.locator("#native-workspace-context textarea, #native-workspace-context input").first).to_have_value(name)
                def exit_position(name,obj,x,y,ax,ay):
                    room(name)
                    select(page,"native-hotspot",obj)
                    destination="BoatCabin" if name=="Harbor" else "Harbor"
                    arrival=page.locator("#native-arrival-target textarea, #native-arrival-target input").first
                    expect(arrival).to_have_value(re.compile(r"^"+destination+r": (Raumstart|Ankunft) "))
                    for id_,value in (("native-exit-x",x),("native-exit-y",y),("native-arrival-x",ax),("native-arrival-y",ay)):
                        field=page.locator(f"#{id_} input");field.fill(str(value));field.press("Tab")
                    page.locator("#native-exit-save").click()
                    expect(native_report).to_have_value(f"Raumausgang {obj} für {name} gespeichert")
                    expect(arrival).to_have_value(f"{destination}: Ankunft {ax},{ay}")
                exit_position("Harbor","DoorRouteEnterBoatCabin",55,96,94,125)
                exit_position("BoatCabin","BackRouteEnterBoatCabin",91,80,65,122)
                page.locator("#native-walkbox-index input").fill("1")
                await_walkbox_selection(page,"BoatCabin",1)
                page.locator("#native-walkbox-corners textarea").fill(CORNERS)
                page.locator("#native-walkbox-add").click()
                expect(native_report).to_have_value(re.compile("Walkbox 1 für BoatCabin gespeichert"))
                text_panel=page.locator("#room-story-subtitles")
                text_panel.locator("button").first.press("Enter")
                select(page,"room-story-subtitle-align","Zentriert")
                for id_,val in (("x",160),("y",18),("right",304)):
                    field=page.locator(f"#room-story-subtitle-{id_} input");field.fill(str(val));field.press("Tab")
                page.locator("#room-story-subtitle-save").click()
                expect(native_report).to_have_value("Story-Untertitel gespeichert.")
                art=page.locator("#scene-artwork")
                art.locator("button").first.press("Enter")
                def fit(name,path,labels,proof):
                    room(name)
                    art.locator("#scene-artwork-load").click()
                    expect(art.locator("#scene-artwork-context textarea, #scene-artwork-context input").first).to_have_value(name)
                    if path:
                        art.locator("#scene-artwork-source input[type=file]").set_input_files(str(path))
                        expect(art.locator("#scene-artwork-source")).to_contain_text(path.name)
                    picker=art.locator("#scene-artwork-objects")
                    for label in labels:
                        option=picker.get_by_role("option",name=label,exact=True)
                        if not option.is_visible(): picker.get_by_role("combobox").click()
                        option.click()
                    art.locator("#scene-artwork-review").click()
                    expect(art.locator("#scene-artwork-status textarea, #scene-artwork-status input").first).to_have_value(f"Kulisse und {len(labels)} Klickbereiche geprüft. Noch nicht übernommen.")
                    art.locator("#scene-artwork-preview").screenshot(path=str(output/proof))
                    art.locator("#scene-artwork-adopt").click()
                    expect(art.locator("#scene-artwork-status textarea, #scene-artwork-status input").first).to_have_value("Bilder übernommen.")
                fit("BoatCabin",SOURCE,["back (BackRouteEnterBoatCabin)","Vaters Fernrohr (OldTelescope)"],"autoren-hafenboot-kulisse.png")
                fit("Harbor",None,["Hafenboot betreten (DoorRouteEnterBoatCabin)"],"autoren-hafenboot-zugang.png")
                download(page,"studio-project-save","studio-project-download",target)
            else:
                select_studio_tab(page,"Native Interaktionsabläufe")
                select(page,"native-room","BoatCabin")
                expect(page.locator("#native-workspace-context textarea, #native-workspace-context input").first).to_have_value("BoatCabin")
                page.locator("#native-room-workspace").locator("#native-workspace-image").screenshot(path=str(output/"autoren-hafenboot-mobil.png"))
            download(page,"native-game-export-button","native-game-export-file",output/("das-geheimnis-des-leuchtturms.zip" if width==1440 else "mobil.zip"))
            page.context.close()
        browser.close()
    saved_story,saved_native=parse_studio_project(target.read_text())
    assert parse_story_document(saved_story)==parse_story_document(proposal.story_json)
    saved=parse_document(saved_native)
    assert saved==expected_model
    assert saved.rooms[1:4]==original.rooms[1:4]
    assert (output/"das-geheimnis-des-leuchtturms.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))

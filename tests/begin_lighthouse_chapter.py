"""New independent playable prologue, authored in the existing Studio controls."""
from pathlib import Path
import os
import re
import sys
from io import BytesIO

from PIL import Image
from playwright.sync_api import expect, sync_playwright
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.story_document import parse_story_document
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_new_project import new_adventure
from adventure_studio.studio_service import change_position
from adventure_studio.studio_sequences import compose_story_project, author_exit_position, author_room_walkbox, author_room_camera_plan, import_room_sound
from adventure_studio.studio_shared_artwork import ArtSource, prepare_shared_artwork
from adventure_studio.studio_room_ambience import prepare_room_ambience
from gradio_browser_v6_costume_preload import download
from author_lighthouse_chapter import select
from studio_browser_tabs import select_studio_tab
from gradio_browser_lighthouse import await_walkbox_selection

VALUES=("Nachtwache","Mara muss vor dem Sturm Fennas Hafenboot aufsuchen.",
        "Kai","Fenna hat den Messingschlüssel vor dem Wachhaus zurückgelassen.",
        "Kajüte","Im Schiff wartet das Logbuch der Nachtwache.",
        "Schlüssel","Der Messingschlüssel öffnet das Hafenboot.","Die Nachtwache beginnt.")
START="StartKai"
GOAL="GoalKajute"
KEY="ItemSchlussel"
CORNERS={START:"10,111; 629,111; 629,141; 10,141",GOAL:"10,111; 309,111; 309,141; 10,141"}

def png(im):
    stream=BytesIO(); im.save(stream,format="PNG");return stream.getvalue()

def media(source, output):
    # Reuse actual authorized Lighthouse original assets, not target project data.
    # These are regular image and audio input files for the new independent story.
    _, raw=parse_studio_project(source.read_text())
    old=parse_document(raw)
    harbor,cabin=(next(r for r in old.rooms if r.name==n) for n in ("Harbor","BoatCabin"))
    def image(room,pixels,size):
        im=Image.frombytes("P",size,bytes(pixels));im.putpalette(bytes(c for rgb in room.palette for c in rgb));return im.convert("RGB")
    harbor_art=image(harbor,harbor.pixels,(640,200))
    cabin_art=image(cabin,cabin.pixels,(640,200)).crop((0,0,320,200))
    key=next(h for h in harbor.hotspots if h.id=="WorkshopKey")
    key_art=image(harbor,key.sprite_pixels,(key.width,key.height))
    door=harbor_art.crop((55,96,71,112))
    files=[]
    for room,obj,state,im,label in ((START,None,1,harbor_art,"kai"),(GOAL,None,1,cabin_art,"kajute"),
              (START,KEY,1,key_art,"messingschlussel"),(START,"Door",1,door,"boot-geschlossen"),(START,"Door",2,door,"boot-offen")):
        data=png(im);path=output/f"original-{label}.png";path.write_bytes(data);files.append((ArtSource(room,data,obj,state),path))
    voc=next(s.voc for s in old.sound_assets if s.id=="HarborWache")
    sound=output/"original-nachtwache.voc";sound.write_bytes(voc)
    return raw,files,sound

def expected_project(source,output):
    raw,files,sound=media(source,output)
    draft=new_adventure(*VALUES,current_native=raw,reuse_hero=True,reuse_style=True)
    story,native=parse_studio_project(draft)
    story=change_position(story,KEY,200,100).story_json
    native=compose_story_project(story,native)
    native=author_exit_position(native,START,"Door",55,96,arrival_position=(94,125))
    for room in (START,GOAL):
        native=author_room_walkbox(native,room,1,CORNERS[room])
    native=author_room_camera_plan(native,START,65,122,"",True)
    native=prepare_shared_artwork(native,[asset for asset,_ in files]).project
    native=import_room_sound(native,START,"OriginalWache",str(sound))
    native=prepare_room_ambience(native,f"{START}|OriginalWache",[START,GOAL],"Wache","Nachtwache",False).project
    return draft,story,compose_story_project(story,native),files,sound

def author(source, output):
    output.mkdir(parents=True,exist_ok=True)
    draft,story,native,files,sound=expected_project(source,output)
    target=output/"nachtwache.studio.json"
    seed=output/"nachtwache-entwurf.studio.json"
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**({'executable_path':os.environ['STUDIO_CHROMIUM']} if os.environ.get('STUDIO_CHROMIUM') else {'channel':'chrome'}),headless=True,args=['--no-sandbox'])
        expect.set_options(timeout=60000)
        page=browser.new_page(viewport={'width':1440,'height':930},accept_downloads=True)
        page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
        def field(id_): return page.locator(f"#{id_} textarea, #{id_} input").first
        def open_project(path):
            page.locator('#studio-project-file input[type=file]').set_input_files(str(path))
            expect(field('story-change-report')).to_have_value('Gemeinsames Studio-Projekt geladen')
        def fill(id_,val):
            f=field(id_);f.fill(str(val));f.press("Tab")
        panel=page.locator("#new-adventure")
        panel.locator("button").first.press("Enter")
        fields=("chapter","synopsis","start","start-description","goal","goal-description","item","item-description","ending")
        for key,value in zip(fields,VALUES):fill("new-adventure-"+key,value)
        # From initial Studio state (no uploaded project), create and validate
        # an independent story first; it must not contain the sample content.
        empty=output/"nachtwache-ohne-vorlage.studio.json"
        download(page,"new-adventure-create","new-adventure-download",empty)
        es,en=parse_studio_project(empty.read_text())
        assert es==parse_studio_project(draft)[0] and not parse_document(en).costumes
        # Reuse only the selected original protagonist as author-provided media.
        open_project(source)
        panel.locator("#new-adventure-hero input[type=checkbox]").check()
        panel.locator("#new-adventure-style input[type=checkbox]").check()
        download(page,"new-adventure-create","new-adventure-download",seed)
        assert parse_studio_project(seed.read_text())==parse_studio_project(draft)
        panel.screenshot(path=str(output/"autoren-nachtwache-projektanlage.png"))
        # New separate project; original is not mutated.
        page.context.close()
        page=browser.new_page(viewport={'width':1440,'height':930},accept_downloads=True)
        page.goto("http://127.0.0.1:7860/",wait_until="domcontentloaded")
        open_project(seed)
        select_studio_tab(page,"Native Interaktionsabläufe")
        report=field("native-project-report")
        def room(name):
            select(page,"native-room",name)
            expect(field("native-workspace-context")).to_have_value(name)
        room(START)
        select(page,"native-hotspot",KEY)
        fill("native-exit-x",200);fill("native-exit-y",100)
        page.locator("#native-hotspot-save").click()
        expect(report).to_have_value("Story-Position prüfen, Änderung bestätigen und Story-Räume erneut übernehmen")
        page.get_by_role("button",name="Geprüfte Änderung jetzt übernehmen",exact=True).click()
        expect(field("story-change-report")).to_have_value(re.compile("ÜBERNOMMEN:"))
        page.locator("#native-sync").click()
        expect(report).to_have_value(re.compile("Story-Räume übernommen"))
        select(page,"native-hotspot","Door")
        expect(field("native-arrival-target")).to_have_value(re.compile("^"+GOAL+": Raumstart "))
        for id_,value in (("native-exit-x",55),("native-exit-y",96),("native-arrival-x",94),("native-arrival-y",125)):fill(id_,value)
        page.locator("#native-exit-save").click()
        expect(report).to_have_value(f"Raumausgang Door für {START} gespeichert")
        # Complete the start-room form before switching rooms. Its camera
        # context is distinct from the workspace/geometry context.
        page.wait_for_function("""() => {
            const im=document.querySelector('#native-camera-ego-preview img');
            return im && im.complete && im.naturalWidth===640;
        }""")
        fill("native-camera-ego-x",65);fill("native-camera-ego-y",122);fill("native-camera-cues","")
        page.locator("#native-camera-stationary input[type=checkbox]").check()
        page.locator("#native-camera-add").click()
        expect(report).to_have_value(re.compile("Ego-Weltstart und native Kamerafolge übernommen"))
        for name in (START,GOAL):
            room(name)
            fill("native-walkbox-index",1)
            await_walkbox_selection(page,name,1)
            fill("native-walkbox-corners",CORNERS[name])
            page.locator("#native-walkbox-add").click()
            expect(report).to_have_value(re.compile(f"Walkbox 1 für {name} gespeichert"))
        art=page.locator("#native-shared-art");art.locator("button").first.press("Enter")
        listing=art.locator("#native-shared-art-list textarea");captions=[]
        for asset,path in files:
            room(asset.room)
            if asset.object_id: select(page,"native-hotspot",asset.object_id)
            art.locator("#native-shared-art-kind").get_by_role("radio",name="Objektbild" if asset.object_id else "Hintergrund",exact=True).check()
            if asset.object_id:select(page,"native-shared-art-state",f"IM0{asset.state}")
            art.locator("#native-shared-art-source input[type=file]").set_input_files(str(path))
            expect(art.locator("#native-shared-art-source")).to_contain_text(path.name)
            art.locator("#native-shared-art-add").click()
            captions.append(f"{asset.room} / {asset.object_id or 'Hintergrund'}"+(f" IM0{asset.state}" if asset.object_id else ""))
            expect(listing).to_have_value("\n".join(captions))
            expect(art.locator("#native-shared-art-source input[type=file]")).to_be_attached()
        art.locator("#native-shared-art-review").click()
        expect(field("native-shared-art-status")).to_have_value(re.compile("5 Bilder, \\d+ gemeinsame Kunstfarbplätze"))
        art.locator("#native-shared-art-preview").screenshot(path=str(output/"autoren-nachtwache-grafik.png"))
        art.locator("#native-shared-art-adopt").click()
        expect(field("native-shared-art-status")).to_have_value("Bilder übernommen.")
        room(START)
        fill("native-voc-id","OriginalWache")
        page.locator("#native-voc-file input[type=file]").set_input_files(str(sound))
        page.get_by_role("button",name="VOC dem Raum zuweisen",exact=True).click()
        expect(report).to_have_value(re.compile(f"VOC OriginalWache für {START} gespeichert"))
        ambience=page.locator("#room-ambience");ambience.locator("button").first.press("Enter")
        ambience.locator("#room-ambience-load").click()
        expect(field("room-ambience-loaded")).to_have_value("Räume und Töne geladen.")
        select(page,"room-ambience-source",f"{START}: OriginalWache")
        picker=ambience.locator("#room-ambience-targets")
        for name in (START,GOAL):
            option=picker.get_by_role("option",name=name,exact=True)
            if not option.is_visible(): picker.get_by_role("combobox").click()
            option.click()
        ambience.locator("#room-ambience-review").click()
        expect(field("room-ambience-summary")).to_have_value(re.compile(f"{START}: {START}Wache[\\s\\S]*{GOAL}: {GOAL}Wache"))
        ambience.locator("#room-ambience-adopt").click()
        expect(field("room-ambience-summary")).to_have_value("Raumkulisse gespeichert.")
        download(page,"studio-project-save","studio-project-download",target)
        download(page,"native-game-export-button","native-game-export-file",output/"nachtwache.zip")
        page.context.close()
        page=browser.new_page(viewport={'width':430,'height':930},accept_downloads=True)
        page.goto('http://127.0.0.1:7860/',wait_until='domcontentloaded')
        open_project(target)
        select_studio_tab(page,"Native Interaktionsabläufe")
        room(GOAL)
        page.locator("#native-room-workspace").locator("#native-workspace-image").screenshot(path=str(output/"autoren-nachtwache-mobil.png"))
        download(page,"native-game-export-button","native-game-export-file",output/"mobil.zip")
        browser.close()
    saved_story,saved_native=parse_studio_project(target.read_text())
    assert saved_story==story and parse_document(saved_native)==parse_document(native)
    assert (output/"nachtwache.zip").read_bytes()==(output/"mobil.zip").read_bytes()

if __name__=="__main__":
    author(*map(Path,sys.argv[1:]))
